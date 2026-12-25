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

- [X] T001 Create the plugin entry point `plugins/discourse-community-links/plugin.rb` with `enabled_site_setting :community_links_enabled`, and `plugins/discourse-community-links/about.json` following the bundled plugin layout of `plugins/discourse-solved/`
- [X] T002 [P] Define the four plugin settings in `plugins/discourse-community-links/config/settings.yml`: `community_links_enabled` (default `false`, admin only, not client-exposed); `community_links_max_links` (default `10`); `community_links_max_file_size_mb` (default `25`, ceiling `100`); `community_links_backfill_topic_count` (default `30`, `0` disables the initial copy). Canonical source: `data-model.md` `Site settings` table, settings `community_links_enabled`, `community_links_max_links`, `community_links_max_file_size_mb`, `community_links_backfill_topic_count`
- [X] T003 [P] Create empty locale files `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with the plugin's top-level keys (sentence case, placeholders not split strings)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, signing, outbound transport, SSRF allowance, the feature gate and the shared delivery pipeline. MUST complete before any user story.

**CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (migration skill applies: `.skills/discourse-migration`)

- [X] T004 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_links.rb` for table `community_links_links`. Columns per `data-model.md` `Link` (`status` enum, `role` enum, `partner_title` string(200), `partner_address` string(500), `partner_handle` string(60), `invite_token_digest`, `invite_expires_at`, `invite_consumed_at`, `secret_current` encrypted, `secret_previous` encrypted, `secret_rotated_at`, `removed_at`, `removed_by_id`, `creator_id`, `partner_file_hosts` jsonb, `partner_profile_version`, `partner_profile_read_at`, `last_delivered_out_at`, `last_delivered_in_at`). Partial unique index on `partner_address` where `status <> 'removed'`; unique index on `partner_handle`
- [X] T005 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_bridges.rb` for `community_links_bridges`. Columns per `data-model.md` `Bridge` (`direction` default `two_way`, `status`, `proposed_by_id`, `proposed_side`, `accepted_by_id`, `accepted_at`, `paused_at`, `removed_at`, `partner_group_id`, `backfill_status`, `remote_category_key`, `remote_category_name`, `local_category_id`). Partial unique index on `local_category_id` where `status <> 'removed'`
- [X] T006 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_mirrored_topics.rb` for `community_links_mirrored_topics` per `data-model.md` `MirroredTopic` (`topic_id` unique; unique `(bridge_id, origin_site, origin_topic_id)`; `origin_seq` and `outbound_seq` bigint)
- [X] T007 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_mirrored_posts.rb` for `community_links_mirrored_posts` per `data-model.md` `MirroredPost` (`post_id` unique; unique `(mirrored_topic_id, origin_post_id)`; `author_kind` enum; `origin_parent_post_id` nullable)
- [X] T008 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_remote_authors.rb` for `community_links_remote_authors` per `data-model.md` `RemoteAuthor` (unique `(link_id, partner_user_key)`; `user_id` unique)
- [X] T009 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_deliveries.rb` for `community_links_deliveries` per `data-model.md` `Delivery` (`delivery_uuid` unique; indexes `(link_id, direction, created_at)`, `(status, next_attempt_at)`, `(bridge_id, topic_seq)`)
- [X] T010 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_partner_profiles.rb` for `community_links_partner_profiles` per `data-model.md` `PartnerProfile` (`link_id` unique, `payload` jsonb, `fetched_at`, `last_error`)
- [X] T011 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_email_fingerprints.rb` for `community_links_email_fingerprints` per `data-model.md` `EmailFingerprint` (`user_id` unique; `fingerprint` string(64) unique)
- [X] T012 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_review_mirrors.rb` for `community_links_review_mirrors` per `data-model.md` `ReviewMirror` (`reviewable_id` unique; `link_id`; `remote_reviewable_key`; `resolved_at`)

### Models

- [X] T013 [P] Create `plugins/discourse-community-links/app/models/community_links/link.rb`. Enforce `data-model.md` `Link.status` (`pending`, `active`, `removed`; `removed` is terminal), `Link.role` (`inviter`, `acceptor`), `Link.partner_title` (string(200)), `Link.partner_address` (string(500), unique among non-removed links), `Link.partner_handle` (string(60), unique per site), `Link.secret_current` and `Link.secret_previous` as encrypted attributes (never serialized)
- [X] T014 [P] Create `plugins/discourse-community-links/app/models/community_links/bridge.rb`. Enforce `data-model.md` `Bridge.direction` (`two_way` default, `receive_only`, `send_only`), `Bridge.status` (`proposed`, `active`, `paused`, `removed`), `Bridge.proposed_side` (`local`, `remote`), `Bridge.backfill_status` (`not_started`, `running`, `done`, `disabled`), `Bridge.local_category_id` (unique among non-removed bridges), `Bridge.remote_category_key`, `Bridge.remote_category_name`, `Bridge.paused_at`, `Bridge.partner_group_id`
- [X] T015 [P] Create `plugins/discourse-community-links/app/models/community_links/mirrored_topic.rb`. Enforce `data-model.md` `MirroredTopic.topic_id` (unique), `MirroredTopic.origin_site`, `MirroredTopic.origin_topic_id`, unique `(bridge_id, origin_site, origin_topic_id)`, `MirroredTopic.origin_seq`, `MirroredTopic.outbound_seq`
- [X] T016 [P] Create `plugins/discourse-community-links/app/models/community_links/mirrored_post.rb`. Enforce `data-model.md` `MirroredPost.author_kind` (`local`, `remote_author`, `matched_user`), `MirroredPost.origin_post_id`, `MirroredPost.origin_parent_post_id` (nullable), `MirroredPost.partner_moderator`, `MirroredPost.hidden_on_origin`, `MirroredPost.deleted_at`
- [X] T017 [P] Create `plugins/discourse-community-links/app/models/community_links/remote_author.rb`. Enforce `data-model.md` `RemoteAuthor.partner_user_key`, `RemoteAuthor.partner_username`, `RemoteAuthor.partner_display_name`, `RemoteAuthor.partner_avatar_url` (nullable), `RemoteAuthor.partner_profile_url`, `RemoteAuthor.user_id` (unique)
- [X] T018 [P] Create `plugins/discourse-community-links/app/models/community_links/delivery.rb`. Enforce `data-model.md` `Delivery.delivery_uuid` (unique), `Delivery.direction` (`outbound`, `inbound`), `Delivery.event` (the event list in `Delivery` events), `Delivery.status` (`queued`, `sending`, `applied`, `held`, `failed`, `refused`, `duplicate`, `expired`), `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.last_error` (string(500), nullable), `Delivery.topic_seq`, `Delivery.payload_digest`, `Delivery.body` (nullable, cleared on success), `Delivery.queued_at`, `Delivery.applied_at`
- [X] T019 [P] Create `plugins/discourse-community-links/app/models/community_links/partner_profile.rb`. Enforce `data-model.md` `PartnerProfile` (`link_id` unique; `payload`; `fetched_at`; `last_error`)
- [X] T020 [P] Create `plugins/discourse-community-links/app/models/community_links/email_fingerprint.rb`. Enforce `data-model.md` `EmailFingerprint.user_id` (unique) and `EmailFingerprint.fingerprint` (string(64), unique, lowercase hex). Never expose through serializers
- [X] T021 [P] Create `plugins/discourse-community-links/app/models/community_links/review_mirror.rb`. Enforce `data-model.md` `ReviewMirror.reviewable_id` (unique), `ReviewMirror.link_id`, `ReviewMirror.remote_reviewable_key`, `ReviewMirror.resolved_at`

### Security primitives and transport

- [X] T022 Verify ActiveRecord encryption is configured in this checkout for `Link.secret_current` and `Link.secret_previous` (research R-06 VERIFY). If it is not, derive the encryption key from `Rails.application.secret_key_base` and record the choice in `data-model.md` `Link` and in `research.md` R-06
- [X] T023 [P] Create `plugins/discourse-community-links/lib/community_links/fingerprint.rb`: SHA-256 of the lowercased primary email, lowercase hex, 64 characters (`data-model.md` `EmailFingerprint.fingerprint`). Must never log its input or output
- [X] T024 [P] Create `plugins/discourse-community-links/lib/community_links/signing.rb`: HMAC-SHA256 over `timestamp + "." + delivery_uuid + "." + raw_body`, header value `v1=<hex>`, constant-time comparison, accept current secret or previous secret while `Link.secret_rotated_at` + 24 hours is open (`data-model.md` `Link.secret_previous`, `Link.secret_rotated_at`), reject timestamps more than 5 minutes off
- [X] T025 Core change for per-link reachability (research R-02, FR-038): in `lib/final_destination/ssrf_detector.rb` and `lib/final_destination.rb`, add a per-call scoped allowance that admits only the exact hosts passed in (partner address host and that link's announced file hosts). Apply it at connect time and on every redirect hop in `FinalDestination#get`. It must not open other internal addresses or change `SiteSetting.allowed_internal_hosts`. Comments describe the mechanism only (no plugin names). This change requires security review before merge (see T129)
- [X] T026 Create `plugins/discourse-community-links/lib/community_links/protocol_client.rb`: all partner calls go through `FinalDestination::HTTP` with signed headers (`X-Community-Links-Protocol`, `-Link`, `-Timestamp`, `-Delivery`, `-Signature`). Scoped allowance built from `Link.partner_address` and `Link.partner_file_hosts`. Downloads use a 30-second timeout and at most 3 redirects. No `verify: false` or other weakened TLS mode. Depends on T024 and T025

### Gate, routes and controllers

- [X] T027 Update `plugins/discourse-community-links/plugin.rb` so every hook, route handler and job returns early when `community_links_enabled` is off (FR-048). Append routes from `plugins/discourse-community-links/config/routes.rb`: partner routes under `/community-links/v1` (skip session and CSRF for these routes only, research R-04 VERIFY), admin routes under `/admin/plugins/community-links`, bridge manager routes under `/community-links`
- [X] T028 [P] Create `plugins/discourse-community-links/lib/community_links/enabled_setting_validator.rb` and reference it from `community_links_enabled` in `plugins/discourse-community-links/config/settings.yml`. Refuse enabling unless `enable_category_group_moderation` is on, and tell the administrator to turn it on first (FR-049, `contracts/admin-api.md` Permission model)
- [X] T029 [P] Create `plugins/discourse-community-links/app/controllers/admin/community_links/base_controller.rb`: admin only via `guardian.is_admin?` (FR-006), JSON responses, 403 for everyone else
- [X] T030 [P] Create `plugins/discourse-community-links/lib/community_links/staff_log.rb`: wrap `StaffActionLogger#log_custom` with the custom types in `data-model.md` `Staff action log entries`, recording acting user, link or bridge identifier and partner title. Must never record secrets, fingerprints or email addresses (FR-051)
- [X] T031 [P] Create `plugins/discourse-community-links/lib/community_links/echo_guard.rb`: thread-local flag that suppresses outbound capture while an inbound change is applied (research R-08)
- [X] T032 [P] Create `plugins/discourse-community-links/lib/community_links/payload/parse.rb`: validate the delivery envelope (`event`, `bridge`, `queued_at`, `origin.site`, `origin.topic_id`, `origin.topic_seq`, `data`), refuse unknown events with `400 unknown_event`, refuse any cooked or HTML field (FR-022)
- [X] T033 Create `plugins/discourse-community-links/app/controllers/community_links/base_controller.rb`: HMAC verification via `lib/community_links/signing.rb`; `X-Community-Links-Protocol` must be `1` (else `400 unsupported_protocol`); stale or bad signature `401`; link pending, removed or inactive `403`; unknown link `404`; body over 5 MB `413`; per-link rate limit `429` with `Retry-After`; error shape `{ "error", "message" }` with no secrets, fingerprints or emails. Depends on T024 and T027

### Delivery pipeline

- [X] T034 Create `plugins/discourse-community-links/app/services/community_links/delivery/enqueue.rb` (Service::Base, see `.skills/discourse-service-authoring`): create a `Delivery` row with `status` `queued`, `body` (raw Markdown envelope), `payload_digest`, `queued_at`, `event`, `bridge_id` (nullable for link-level notices), then enqueue the outbound job. Depends on T018
- [X] T035 Create `plugins/discourse-community-links/app/jobs/regular/community_links_deliver_outbound.rb`: send through `lib/community_links/protocol_client.rb`, retry with exponential backoff from 1 minute up to a 6-hour cap for 7 days, then `failed` (`Delivery.attempts`, `Delivery.next_attempt_at`). Set `Delivery.status` to `sending` then `applied`; clear `Delivery.body` on success; keep `Delivery.last_error` at or under 500 characters with no secrets. On a partner `404 bridge_unknown` call the mark-removed service (T108). Skip and keep `queued` while the bridge is paused (FR-014). Depends on T026 and T034
- [X] T036 Create `plugins/discourse-community-links/app/services/community_links/delivery/receive.rb`: for an inbound delivery, check link active (else `403`), check bridge exists and is active or paused (else `404` or `403`), check `delivery_uuid` seen within 30 days (`Delivery.status` `duplicate`, answer `200`, do not apply, FR-040), check a reused `delivery_uuid` with a different body (`409`), store an inbound `Delivery` row, enqueue the apply job. Depends on T018 and T033
- [X] T037 Create `plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb`: apply inbound deliveries per topic in `topic_seq` order, holding gaps (FR-041, `Delivery.topic_seq`, `MirroredTopic.origin_seq`). Set `Delivery.status` (`applied`, `held`, `failed`, `refused`), `Delivery.applied_at`, and `Link.last_delivered_in_at`. Run inside `EchoGuard` (T031). Handlers are registered in US3. Depends on T031 and T036

**Checkpoint**: Foundation ready. Schema, signing, transport, gate and delivery pipeline exist. User story work can start.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: An administrator on one site invites a partner by address. The partner's administrator previews the invite, confirms, and both sides show the link as active. The secret is created once, stored encrypted and never shown again.

**Independent Test**: Two test sites are linked with the invite-and-accept flow. Both sites show the link as active with the partner's title and address. No content has crossed yet.

- [X] T038 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/invite.rb`: admin only, enforce the link limit inside a transaction with a row lock (FR-003, `Site settings` `community_links_max_links`), create a `pending` `Link` with `role` `inviter`, store only the digest in `Link.invite_token_digest` with `Link.invite_expires_at` 7 days out, set `Link.creator_id`, `Link.partner_title` from the entered name. Return the base64url code `{address, token}` once. Staff log `community_link_invited`. Canonical: `data-model.md` `Link.status`, `Link.role`, `Link.partner_title`, `Link.invite_token_digest`, `Link.invite_expires_at`, `Link.creator_id`
- [X] T039 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/consume.rb` for the inviting side. Preview: check digest, not consumed, not expired; return title, base address, logo, file hosts, protocol versions; do not consume (errors `404 unknown_token`, `403 invite_used`, `403 invite_expired`). Accept: consume atomically (`Link.invite_consumed_at`, clear `Link.invite_token_digest`), create `Link.secret_current`, set status `active` after the response is sent, refuse with `403 link_limit_reached` when full. Canonical: `data-model.md` `Link.invite_consumed_at`, `Link.secret_current`
- [X] T040 [US1] Create `plugins/discourse-community-links/app/controllers/community_links/handshake_controller.rb`: `GET /handshake/preview` and `POST /handshake/accept`, authenticated by invite token only, no session or CSRF (research R-04). Delegates to T039. Depends on T033 and T039
- [X] T041 [US1] Create `plugins/discourse-community-links/app/services/community_links/profile/build.rb` and `plugins/discourse-community-links/app/controllers/community_links/profile_controller.rb` for signed `GET /profile`: `title`, `base_address`, `logo_url`, `file_hosts` (this site's upload host, see D4), `protocol_versions` `[1]`, `profile_version`. Depends on T033
- [X] T042 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/accept.rb` for the acceptor: call partner `POST /handshake/accept` through `lib/community_links/protocol_client.rb` (T026), store the returned secret encrypted in `Link.secret_current`, set `Link.role` `acceptor`, `Link.partner_address` (normalised scheme and host), `Link.partner_title`, `Link.partner_handle` (derived from title, unique per site with suffix), `Link.partner_file_hosts`, status `active`. Enforce the link limit. Never return the secret to the caller. Staff log `community_link_accepted`. Depends on T026 and T030
- [X] T043 [US1] Create `plugins/discourse-community-links/app/services/community_links/handshake/preview.rb` for the acceptor: call partner `GET /handshake/preview` with the pasted code. Store nothing. Return title, base address, logo, file hosts, expiry. Errors `422 invalid_code`, `422 invite_used`, `422 invite_expired`, `422 partner_unreachable`. Canonical: `data-model.md` `Link.partner_address`. Depends on T026
- [X] T044 [US1] Create `plugins/discourse-community-links/app/controllers/admin/community_links/links_controller.rb` actions `create` (invite, `201`, `422 link_limit_reached`), `preview` (`POST links/preview.json`) and `accept` (`POST links/accept.json`, `201`). The response never includes the secret. Depends on T029, T038, T042, T043
- [X] T045 [US1] Register the admin plugin page and sidebar entry for the link list in `plugins/discourse-community-links/plugin.rb` (`add_admin_route`), with a placeholder page that US8 fills in
- [X] T046 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/invite-form.gjs`: FormKit form for the partner name, then show the code once with copy action and expiry date. Use ui-kit primitives (`d-*`), sentence case, translatable strings. Calls the endpoint from T044
- [X] T047 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/accept-form.gjs`: FormKit form to paste the code, a preview step showing partner title, logo and address, and a confirm button. Nothing is stored before confirm. Calls the endpoints from T044

**Checkpoint**: User Story 1 is functional. Two sites can be linked.

---

## Phase 4: User Story 2 - Bridge a category by choice (Priority: P1)

**Goal**: A bridge manager proposes a bridge between a category on one site and a public category on the partner. The partner's bridge manager accepts. The bridge becomes active on both sides and the recent topics are copied.

**Independent Test**: Propose a bridge between two categories, accept it on the partner side, and confirm the bridge is `active` on both sides and the recent topics appear on the other side.

**Depends on**: User Story 1 (an active link).

- [X] T048 [US2] Create `plugins/discourse-community-links/app/services/community_links/categories/list.rb` and `plugins/discourse-community-links/app/controllers/community_links/categories_controller.rb` for signed `GET /categories`. List only publicly visible categories (FR-009) with `key`, `name`, `parent_key`, and `bridgeable` set false when the category already belongs to a non-removed bridge (`Bridge.local_category_id`). Depends on T033
- [X] T049 [US2] Create `plugins/discourse-community-links/app/services/community_links/categories/fetch_remote.rb`: signed `GET /categories` through the protocol client. Cache in `PartnerProfile.payload`, `PartnerProfile.fetched_at`, `PartnerProfile.last_error`, keyed by `PartnerProfile.link_id`. Depends on T026
- [X] T050 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb`: guard bridge manager (member of the category's moderation group) or admin (FR-007), link `active`, category publicly visible (FR-009), category not already bridged, `enable_category_group_moderation` on (FR-049). Create `Bridge` with `status` `proposed`, `direction` (default `two_way`), `proposed_by_id`, `proposed_side` `local`, `local_category_id`, `remote_category_key`, `remote_category_name`. Enqueue a `bridge_proposed` delivery carrying the proposer-side direction. Staff log `community_link_bridge_proposed`. Canonical: `data-model.md` `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_id`, `Bridge.proposed_side`, `Bridge.remote_category_key`, `Bridge.remote_category_name`, `Bridge.local_category_id`. Depends on T034
- [X] T051 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_proposal.rb` for the partner: store the bridge as `proposed` with `proposed_side` `remote`, invert `receive_only` and `send_only` (research contract 3.1), refuse non-public categories (`403`) and already-bridged categories (`409`), notify the category's bridge managers. Canonical: `data-model.md` `Bridge.proposed_side`, `Bridge.direction`
- [X] T052 [US2] Create `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb` for `POST /bridges` (propose), delegating to T051. Depends on T033 and T051
- [X] T053 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` for the bridge manager on the side that received the proposal: set `Bridge.status` `active`, `Bridge.accepted_by_id`, `Bridge.accepted_at`, call partner `POST /bridges/{bridge}/accept`, set `Bridge.backfill_status` to `running` and enqueue the backfill (T055). Check group moderation is on (FR-049). Staff log `community_link_bridge_accepted`. Depends on T026 and T055
- [X] T054 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_accept.rb` and add `POST /bridges/:bridge/accept` to `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb`. Sets `Bridge.status` `active` on the proposing side and starts its backfill. Depends on T052
- [X] T055 [US2] Create `plugins/discourse-community-links/app/jobs/regular/community_links_backfill_bridge.rb`: enqueue `backfill_topic` deliveries (`topic_seq` ordered) for the most recent `community_links_backfill_topic_count` topics in the bridged category, including closed topics and all their posts (FR-012, research R-15). A count of `0` sets `Bridge.backfill_status` to `disabled`. Otherwise set `running`, then `done`. Canonical: `data-model.md` `Bridge.backfill_status`, `Site settings` `community_links_backfill_topic_count`. Depends on T034
- [X] T056 [US2] Create `plugins/discourse-community-links/lib/community_links/category_scope.rb` (resolve the bridge that covers a category by walking the parent chain, FR-011) and `plugins/discourse-community-links/app/services/community_links/categories/ensure_remote_child.rb` (on the receiving site, create the matching subcategory under the mirrored category on first use). Canonical: `data-model.md` `Bridge.local_category_id` (derived coverage note)
- [X] T057 [US2] Create `plugins/discourse-community-links/app/controllers/community_links/bridge_manager/bridges_controller.rb`: `GET /community-links/categories/:category_id/bridges.json` (`can_manage`, `bridges`, `available_links`), `POST /community-links/categories/:category_id/bridges.json` (propose, `201`), `POST /community-links/bridges/:id/accept.json` (`200`), `GET /community-links/links/:link_id/categories.json`. Authorization via services and Guardian. Depends on T049, T050, T053
- [X] T058 [P] [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/category-bridges.gjs`: bridge list (status, direction, partner title), FormKit proposal form (link select, partner category select from `categories.json`, direction select with `two_way` default), accept action for proposed bridges from the partner. Use ui-kit primitives and sentence case. Calls T057
- [X] T059 [US2] Register the component from T058 on the category edit plugin outlet in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/` (verify the outlet name against core category edit outlets). Depends on T058

**Checkpoint**: User Story 2 is functional. Bridges can be proposed, accepted and backfilled.

---

## Phase 5: User Story 3 - One conversation in two places (Priority: P1)

**Goal**: Topics, replies, edits, status changes, deletes, recoveries and moves in a bridged category appear on the other site in the same order. Each mirrored topic reads the same on both sites.

**Independent Test**: Post a topic on site A in a bridged category, reply on site B, edit the first post on site A, close the topic on site A, move it within the bridged tree. Both sites show the same posts, order, edits, open or closed state and location.

**Depends on**: User Story 2 (active bridges).

### Outbound capture

- [X] T060 [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/build_payload.rb`: build the envelope (`event`, `bridge`, `queued_at`, `origin` with site, topic id and `topic_seq`, `data`) from raw Markdown only (FR-022). Skip whispers, hidden posts, small-action posts (FR-018), private messages and chat. Honour direction: `receive_only` sends nothing (FR-010). Canonical: `data-model.md` `Bridge.direction`. Depends on T034
- [X] T061 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/next_topic_seq.rb`: atomically increment `MirroredTopic.outbound_seq` under a row lock and return the new `topic_seq` (research R-08). Depends on T015
- [X] T062 [US3] Update `plugins/discourse-community-links/plugin.rb` to subscribe to `DiscourseEvent` triggers (`post_created`, `post_edited`, `topic_closed`, `topic_status_updated`, `topic_category_changed`, `post_moved`, `post_destroyed`, `post_recovered`, `topic_trashed`, `topic_recovered`). Each subscriber returns early when the plugin is off or `EchoGuard` is active, and otherwise calls the capture services (T063 to T065). Depends on T031
- [X] T063 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_topic_created.rb`: when a topic is created in a bridged category or subcategory, create `MirroredTopic` (`origin_site` as the site's own address, `origin_topic_id`, `bridge_id`, `topic_id`), enforce one bridge per topic (FR-016), and enqueue `topic_created`. Canonical: `data-model.md` `MirroredTopic.topic_id`, `MirroredTopic.origin_site`, `MirroredTopic.origin_topic_id`, `MirroredTopic.bridge_id`. Depends on T060 and T061
- [X] T064 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_post_changes.rb` for replies (`post_created` with `origin_parent_post_id`), edits (`post_edited`, title, raw, tags and category within the bridged tree only), status changes (`topic_status_changed`, closed, pinned, unlisted, archived, only changed fields), deletes and recoveries (`post_deleted`, `post_recovered`). Canonical: `data-model.md` `MirroredPost.origin_parent_post_id`, `MirroredPost.deleted_at`. Depends on T060
- [X] T065 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_topic_moved.rb`: `topic_moved` with `category_key` within the bridged tree. A move out sends `category_key: null` and `left_bridge: true`, keeps the `MirroredTopic` mapping, and creates no new copy (User Story 3 scenario 7). Canonical: `data-model.md` `MirroredTopic.bridge_id`. Depends on T060

### Inbound apply

- [X] T066 [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_created.rb`: create the topic in the local bridged category via `PostCreator` with `skip_validations` and `skip_rate_limits` (research R-09, FR-020), filed under local category permissions (FR-024). Create `MirroredTopic` and the first `MirroredPost` (`origin_post_id`). Refuse a second mirror of the same topic (FR-016). Canonical: `data-model.md` `MirroredPost.origin_post_id`. Depends on T037
- [X] T067 [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_created.rb`: route by `origin_topic_id` through `MirroredTopic` wherever the topic sits now (FR-021). If the parent (`origin_parent_post_id`) is not mirrored, set `Delivery.status` `held` and retry up to 10 times, 30 seconds apart (FR-042), then `failed` with reason `parent_not_found`. Create `MirroredPost` with `origin_parent_post_id`. Canonical: `data-model.md` `Delivery.attempts`, `Delivery.next_attempt_at`. Depends on T037
- [X] T068 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_edited.rb`: apply title, raw, tags, category (within the bridged tree) and `edited_at`. Cook locally (FR-022). Depends on T037
- [X] T069 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_status_changed.rb`: apply closed, pinned, unlisted and archived, changed fields only. Depends on T037
- [X] T070 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_deleted.rb` and `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_recovered.rb`: set and clear `MirroredPost.deleted_at` through `PostDestroyer` and the recovery service. Canonical: `data-model.md` `MirroredPost.deleted_at`. Depends on T037
- [X] T071 [P] [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_moved.rb`: move within the bridged tree, or on `left_bridge: true` keep the mapping and leave the conversation intact (User Story 3 scenario 7). Canonical: `data-model.md` `MirroredTopic.bridge_id`. Depends on T037
- [X] T072 [US3] Register the handlers from T066 to T071 in `plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb`, keyed by `event`. Enforce per-topic `topic_seq` order and hold gaps (FR-041). Canonical: `data-model.md` `Delivery.topic_seq`. Depends on T037 and T066 to T071
- [X] T073 [US3] Create `plugins/discourse-community-links/app/jobs/regular/community_links_retry_held.rb`: retry held deliveries up to 10 times, 30 seconds apart (FR-042). Canonical: `data-model.md` `Delivery.status`, `Delivery.attempts`, `Delivery.next_attempt_at`. Depends on T037
- [X] T074 [US3] Create `plugins/discourse-community-links/app/controllers/community_links/deliveries_controller.rb` for `POST /deliveries`: call `delivery/receive.rb` (T036) and return `200` with `applied`, `duplicate` or `held`, `202` for held with `retry_in_seconds: 30`, `422` with `reason` after 10 attempts. Depends on T033 and T036

**Checkpoint**: User Story 3 is functional. Topics mirror in both directions in origin order.

---

## Phase 6: User Story 4 - One person, one identity (Priority: P2)

**Goal**: Remote authors appear with a profile that cannot log in. Matched local users are credited to their existing accounts by primary-email fingerprint. Mirrored posts show a partner badge.

**Independent Test**: Post from a user with no account on the other site, then from a user with an active account there and the same email. The first becomes a remote author; the second is credited to their existing account.

**Depends on**: User Story 3 (inbound apply path).

- [X] T075 [US4] Create `plugins/discourse-community-links/app/services/community_links/author/resolve.rb`: return `matched_user` when `EmailFingerprint.fingerprint` matches an active, approved, non-suspended local user (FR-027). Otherwise return a remote author for `(link, partner_user_key)`. A matched user never receives a remote-author profile. Canonical: `data-model.md` `RemoteAuthor.partner_user_key`, `EmailFingerprint.user_id`. Depends on T020
- [X] T076 [P] [US4] Create `plugins/discourse-community-links/app/services/community_links/author/create_remote_user.rb`: create one `RemoteAuthor` per `(link, partner_user_key)` and its plugin-created `User` with `active: false`, no password, and placeholder email `<random>@remote-author.invalid` (research R-10, FR-025). Username `<partner-username>.<link-handle>` with numeric suffix on collision. Canonical: `data-model.md` `RemoteAuthor.user_id`, `RemoteAuthor.partner_username`, `Link.partner_handle`. Depends on T017
- [X] T077 [US4] Update `RemoteAuthor.partner_display_name`, `RemoteAuthor.partner_avatar_url` and `RemoteAuthor.partner_profile_url` on each post from the partner profile. Do not change the username (edge case "Partner renames a remote author"). Avatar fetch uses the media rules (T095). Depends on T075 and T076 and T095
- [X] T078 [P] [US4] Create `plugins/discourse-community-links/lib/community_links/payload/author.rb`: parse the inbound `<author>` object (`partner_user_key`, `username`, `display_name`, `avatar_url`, `profile_url`, `primary_email_fingerprint` validated as 64 lowercase hex characters, `is_moderator`), and build the outbound author from `EmailFingerprint.fingerprint`. Never send a plain email. Canonical: `data-model.md` `EmailFingerprint.fingerprint`
- [X] T079 [P] [US4] Create `plugins/discourse-community-links/app/services/community_links/author/refresh_fingerprint.rb`: create or recompute `EmailFingerprint` for a user (`EmailFingerprint.user_id`, `EmailFingerprint.fingerprint`). Earlier attributions are not reassigned (edge case "Email change"). Canonical: `data-model.md` `EmailFingerprint.user_id`, `EmailFingerprint.fingerprint`
- [X] T080 [US4] Update `plugins/discourse-community-links/plugin.rb` to call `refresh_fingerprint` on primary email change and on user creation. Depends on T079
- [X] T081 [US4] Update `plugins/discourse-community-links/plugin.rb` with `add_to_serializer(:post, ...)` to expose `community_links_origin_label` ("via [partner title]") on mirrored posts, from `Link.partner_title` (FR-028)
- [X] T082 [P] [US4] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/origin-badge.gjs` and register it on the post meta outlet in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/`. Shows the "via [partner title]" badge. Escaped output only
- [X] T083 [P] [US4] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/member-card.gjs` and register it on the user card outlet. Shows "Member of [partner title]" linking to the home profile (FR-026)
- [X] T084 [US4] Update `plugins/discourse-community-links/plugin.rb` with `add_to_serializer` for the remote author's home community (`RemoteAuthor.partner_profile_url`, partner title from `Link.partner_title`) so T083 can render. Depends on T083

**Checkpoint**: User Story 4 is functional. Remote authors and matched users are credited correctly.

---

## Phase 7: User Story 5 - Partner moderators keep the conversation clean (Priority: P2)

**Goal**: Partner moderators act on mirrored content within the bridged category only. Actions and flags sync between sites, and the staff action log records them.

**Independent Test**: As a partner moderator on site A, close a mirrored topic and delete a spam post. Both actions appear on site B. Flag a post on site B; resolving it on site A resolves it on site B.

**Depends on**: User Story 2 (bridge group provisioning), User Story 3 (apply path), User Story 4 (author objects).

- [X] T085 [US5] Create `plugins/discourse-community-links/app/services/community_links/bridge/provision_partner_group.rb`: on acceptance create the staff-only partner-moderators `Group` with no owners and a `CategoryModerationGroup` for the bridged category only (FR-029, FR-031). Set `Bridge.partner_group_id`. Verify no-owner group validity (research R-11 VERIFY). Depends on T053
- [X] T086 [US5] Create `plugins/discourse-community-links/app/services/community_links/moderation/sync_membership.rb`: add the matched local account (by fingerprint) to the bridge's group when a mirrored post says the author is a partner moderator; remove it when a later post says they are not (FR-030). No match means no rights. Uses `GroupUser`. Canonical: `data-model.md` `MirroredPost.partner_moderator`. Depends on T085 and T075
- [X] T087 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_author_moderator_changed.rb`: handle `author_moderator_changed` by calling the sync service (T086). Canonical: `data-model.md` `MirroredPost.partner_moderator`. Depends on T086
- [X] T088 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_moderation.rb`: when a local moderator closes, pins, unlists, deletes, recovers or moves a mirrored topic or post, enqueue `moderation_action` (FR-032) with `origin_post_id` or `null` and the moderator as an author object. Depends on T060
- [X] T089 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_moderation_action.rb`: apply close, pin, unlist, delete, recover and move through existing services. The acting user is the matched local account or remote-author user. With no local match, record against the system user with the partner username in the details. Record with `StaffLog` as `community_link_moderation` (FR-051, research R-12). Depends on T030 and T075
- [X] T090 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_flag.rb`: on a flag of a mirrored post, enqueue `flag_created` with `remote_reviewable_key` and `flag_type`, `reason`, `flagger` author or `null` (FR-033). Depends on T060
- [X] T091 [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_flag_created.rb` and a reviewable type class at `plugins/discourse-community-links/app/models/community_links/reviewable_mirror_flag.rb`, registered in `plugins/discourse-community-links/plugin.rb` with `register_reviewable_type`. Create a local `Reviewable` and `ReviewMirror` (`reviewable_id`, `link_id`, `remote_reviewable_key`). Canonical: `data-model.md` `ReviewMirror.reviewable_id`, `ReviewMirror.remote_reviewable_key`. Depends on T021 and T090
- [X] T092 [P] [US5] Create `plugins/discourse-community-links/app/services/community_links/outbound/capture_review_resolved.rb`: when a local reviewable linked by `ReviewMirror` is resolved, enqueue `review_resolved` with `remote_reviewable_key` and `action` (FR-033). Depends on T060
- [X] T093 [US5] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_review_resolved.rb`: resolve the linked reviewable with the same action inside `EchoGuard`, so no echo is sent (research R-08, R-12). Set `ReviewMirror.resolved_at`. Canonical: `data-model.md` `ReviewMirror.resolved_at`. Depends on T031 and T091

**Checkpoint**: User Story 5 is functional. Moderation and flags sync across sites.

---

## Phase 8: User Story 6 - Images and attachments travel with the post (Priority: P2)

**Goal**: Files in mirrored posts are copied to the receiving site from allowed hosts only. A failed or oversize file does not stop the post.

**Independent Test**: Post a topic with an image and an attachment on site A. Confirm both display on site B, then make site A unreachable and confirm they still display on site B.

**Depends on**: User Story 3 (apply path).

- [X] T094 [P] [US6] Create `plugins/discourse-community-links/lib/community_links/media/allowlist.rb`: a URL is fetchable only if its host equals the partner base host or one of `Link.partner_file_hosts` (lowercased) (FR-035). Other hosts are refused and the link is kept. Canonical: `data-model.md` `Link.partner_file_hosts`
- [X] T095 [US6] Create `plugins/discourse-community-links/app/services/community_links/media/fetch.rb`: `FinalDestination::HTTP` GET through the protocol client with the per-link allowance (research R-13), 30-second timeout, at most 3 redirects with each hop validated. Enforce size limit `community_links_max_file_size_mb` (default 25, ceiling 100, FR-034). Store with `UploadCreator#create_for` and mark with `register_upload_in_use`. Return per-file `{url, status, reason}` with reasons `too_large`, `fetch_failed`, `host_not_allowed`. Canonical: `data-model.md` `Site settings` `community_links_max_file_size_mb`. Depends on T026 and T094
- [X] T096 [US6] Create `plugins/discourse-community-links/app/jobs/regular/community_links_fetch_media.rb`: run the fetch for a delivery's files. On failure, keep the original link and record the reason in `Delivery.last_error` (at most 500 characters, no secrets) without blocking the post (FR-036). Canonical: `data-model.md` `Delivery.last_error`. Depends on T095
- [X] T097 [P] [US6] Create `plugins/discourse-community-links/lib/community_links/payload/rewrite_media.rb`: replace origin file URLs with local upload URLs in raw Markdown before cooking. Failed files keep the origin URL. Depends on T095
- [X] T098 [US6] Update the apply handlers `apply_topic_created.rb`, `apply_post_created.rb` and `apply_post_edited.rb` (T066, T067, T068) to run the media step (T096) and rewrite (T097) before cooking. Depends on T096 and T097
- [X] T099 [US6] Update `plugins/discourse-community-links/app/controllers/community_links/deliveries_controller.rb` to include a `media` array in the `POST /deliveries` response with `url`, `status` and `reason` per file (partner protocol 4.1, FR-036). Depends on T074 and T095
- [X] T100 [P] [US6] Create `plugins/discourse-community-links/app/services/community_links/outbound/attach_inline_files.rb`: when a mirrored post is sent again (for example after an edit), include `inline_base64` only for files the partner does not already have, and apply the size limit (FR-037). Depends on T060
- [X] T101 [US6] Create `plugins/discourse-community-links/app/services/community_links/profile/refresh.rb`: signed `GET /profile` through the protocol client. Update `Link.partner_file_hosts` (lowercased), `Link.partner_profile_version`, `Link.partner_profile_read_at`, and `PartnerProfile.payload`, `PartnerProfile.fetched_at`, `PartnerProfile.last_error`. Canonical: `data-model.md` `Link.partner_profile_version`, `Link.partner_profile_read_at`, `PartnerProfile.payload`. Depends on T026
- [X] T102 [US6] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_partner_profiles.rb`: re-read each active link's profile daily (FR-054). Runs only when the plugin is on. Depends on T101

**Checkpoint**: User Story 6 is functional. Files are copied and failures never block posts.

---

## Phase 9: User Story 7 - Pause, unlink and stop immediately (Priority: P2)

**Goal**: Bridge managers can pause and resume a bridge, and remove it. Either administrator can remove a link, and removal stops all bridges and outbound traffic at once. Mirrored topics stay readable with a notice.

**Independent Test**: Pause a bridge and make changes on both sites. Nothing crosses. Resume and the queued changes arrive. Remove the link and nothing crosses afterwards.

**Depends on**: User Story 2 (bridges), User Story 3 (outbound queue).

- [X] T103 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb`: bridge manager or admin. Set `Bridge.status` `paused` and `Bridge.paused_at`, notify the partner with `POST /bridges/{bridge}/status`, staff log `community_link_bridge_paused`. Outbound deliveries stay `queued` (FR-013, FR-014). Canonical: `data-model.md` `Bridge.paused_at`, `Bridge.status`
- [X] T104 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/resume.rb`: set `Bridge.status` `active` and clear `Bridge.paused_at`. Send queued deliveries in their queued order. Expire deliveries queued more than 7 days ago and tell the administrator some changes were not sent (FR-014, User Story 7 scenario 3). Depends on T105
- [X] T105 [P] [US7] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_expire_queued_changes.rb`: set `Delivery.status` `expired` for queued deliveries older than 7 days and notify the administrator. Canonical: `data-model.md` `Delivery.status`, `Delivery.queued_at`
- [X] T106 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_status.rb` and add `POST /bridges/:bridge/status` to `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb`. Handles `paused`, `active`, `removed`. Responds `404 bridge_unknown` for unknown bridges. Canonical: `data-model.md` `Bridge.status`. Depends on T052
- [X] T107 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb`: bridge manager or admin. Set `Bridge.status` `removed` and `Bridge.removed_at`, stop outbound changes, notify the partner, staff log `community_link_bridge_removed`. Mirrored topics stay readable (FR-015). Canonical: `data-model.md` `Bridge.removed_at`
- [X] T108 [P] [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/mark_removed_by_partner.rb`: when the partner answers that the bridge no longer exists, mark the local bridge `removed` and stop its outbound changes (FR-043). Called from T035. Canonical: `data-model.md` `Bridge.status`
- [X] T109 [US7] Create `plugins/discourse-community-links/app/services/community_links/link/remove.rb`: either site admin. Set `Link.status` `removed`, `Link.removed_at`, `Link.removed_by_id`. Set all of its bridges `removed`, cancel queued outbound deliveries immediately (FR-044), enqueue a signed removal notice with `removed_at` (FR-045), staff log `community_link_removed`. Canonical: `data-model.md` `Link.removed_at`, `Link.removed_by_id`, `Link.status`. Depends on T034
- [X] T110 [US7] Create `plugins/discourse-community-links/app/services/community_links/link/receive_removal.rb` and `plugins/discourse-community-links/app/controllers/community_links/notices_controller.rb` for `POST /link/removal`. Mark the link `removed` and its bridges `removed`, and show the removal notice on affected topics (FR-045). Canonical: `data-model.md` `Link.removed_at`. Depends on T033
- [X] T111 [US7] Update `plugins/discourse-community-links/app/services/community_links/delivery/receive.rb` (T036) with the 72-hour grace rule: accept an inbound delivery only if its `queued_at` is before `Link.removed_at` and the receive time is within 72 hours of removal. Refuse others with `403` (FR-047). Canonical: `data-model.md` `Delivery.queued_at`, `Link.removed_at`. Depends on T036 and T110
- [X] T112 [US7] Update `plugins/discourse-community-links/plugin.rb` so remote authors cannot post in bridged topics of a removed link (FR-046). Use the plugin's post permission hook (verify in implementation). Depends on T110
- [X] T113 [US7] Update `plugins/discourse-community-links/plugin.rb` with `add_to_serializer(:topic_view, ...)` exposing the partner title, `Link.removed_at` and the shared-until date (User Story 7 scenarios 5 and 6)
- [X] T114 [P] [US7] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/topic-notice.gjs` and register it on the topic notice outlet in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/`. Show the partner name and removal date (FR-046). Depends on T113
- [X] T115 [US7] Update `plugins/discourse-community-links/plugin.rb` with a category destroy hook: mark the bridge for that category `removed` and stop outbound changes. Mirrored topics stay as they are (edge case "Category removed on either side"). Depends on T107
- [X] T116 [US7] Add `PUT /community-links/bridges/:id/pause.json`, `PUT .../resume.json` and `DELETE /community-links/bridges/:id.json` to `plugins/discourse-community-links/app/controllers/community_links/bridge_manager/bridges_controller.rb` (`204` on delete). Depends on T057, T103, T104, T107

**Checkpoint**: User Story 7 is functional. Pausing, resuming and unlinking are immediate and safe.

---

## Phase 10: User Story 8 - Administrators can see and control the link (Priority: P3)

**Goal**: Administrators see each link's status, bridge count and last delivery in each direction. They can rotate the secret, and see an activity page with failures and median delivery time. Every admin action is in the staff log.

**Independent Test**: Create a link, make some deliveries, rotate the secret, then check the link list, the activity page and the staff action log.

**Depends on**: User Story 1 (links).

- [X] T117 [P] [US8] Amend `specs/001-community-links/contracts/partner-protocol.md` with the secret rotation notice, which the contract does not define. Add `POST /link/rotation`: signed with the current secret, body carries the new secret, receiver stores it as current and keeps the previous one for 24 hours (FR-005). Record the amendment in `research.md` R-03 (decision D3)
- [X] T118 [US8] Create `plugins/discourse-community-links/app/services/community_links/link/rotate_secret.rb`: admin only. Require `Link.status` `active` (`422 link_not_active`). Move `Link.secret_current` into `Link.secret_previous`, set `Link.secret_rotated_at`, generate a new `Link.secret_current`, send the rotation notice (T117) signed with the old secret, staff log `community_link_secret_rotated`. Respond with `previous_secret_valid_until`. Never return any secret. Canonical: `data-model.md` `Link.secret_current`, `Link.secret_previous`, `Link.secret_rotated_at`. Depends on T117
- [X] T119 [US8] Create `plugins/discourse-community-links/app/services/community_links/link/receive_rotation.rb` and add `POST /link/rotation` to `plugins/discourse-community-links/app/controllers/community_links/notices_controller.rb`. Store the new secret as current (encrypted), keep the previous for 24 hours. Depends on T110 and T117
- [X] T120 [US8] Create `plugins/discourse-community-links/app/controllers/admin/community_links/links_controller.rb` actions `index` (`GET links.json`: `id`, `partner_title`, `partner_address`, `status`, `bridge_count`, `last_delivered_out_at`, `last_delivered_in_at`, never secrets), `rotate_secret` (`POST links/:id/rotate-secret.json`) and `destroy` (`DELETE links/:id.json`, `204`). Canonical: `data-model.md` `Link.last_delivered_out_at`, `Link.last_delivered_in_at`, `Link.status`. Depends on T029, T109, T118
- [X] T121 [P] [US8] Create `plugins/discourse-community-links/app/services/community_links/activity/summarize.rb`: per-day counts of outbound, inbound and failed deliveries (default last 30 days, `from` and `to`), median delivery time as the median of `applied_at` minus `queued_at` over successful deliveries, and failures with `id`, `direction`, `event`, `attempts`, `last_error`, `queued_at`, `status`. Never include a secret, signature, fingerprint or email. Canonical: `data-model.md` `Delivery.applied_at`, `Delivery.queued_at`, `Delivery.last_error`
- [X] T122 [US8] Create `plugins/discourse-community-links/app/controllers/admin/community_links/activity_controller.rb` for `GET links/:id/activity.json`, delegating to T121. Depends on T029 and T121
- [X] T123 [P] [US8] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/link-list.gjs`: `DPageHeader`, `d-table` with partner title, address, status, bridge count, last delivered out and in, empty state. Sentence case and translatable. Calls T120
- [X] T124 [P] [US8] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/link-detail.gjs`: link details, rotate-secret action with confirmation (never shows the value), remove-link action with confirmation. Calls T120
- [X] T125 [P] [US8] Create `plugins/discourse-community-links/assets/javascripts/admin/components/community-links/link-activity.gjs`: deliveries per day table, failures list with reason, median delivery time. Calls T122
- [X] T126 [US8] Verify every admin and bridge action writes a staff log entry through `plugins/discourse-community-links/lib/community_links/staff_log.rb` (invite, accept, remove, rotate, propose, accept bridge, pause, remove bridge, FR-051). Fix any gap found. Canonical: `data-model.md` `Staff action log entries`

**Checkpoint**: User Story 8 is functional. Administrators have full visibility and control.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, privacy hygiene, documentation of verification outcomes and final checks

- [X] T127 [P] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_purge_deliveries.rb`: delete `Delivery` rows older than 30 days (FR-053), and clear `Link.secret_previous` once `Link.secret_rotated_at` is more than 24 hours old. Canonical: `data-model.md` `Retention` table, `Link.secret_previous`
- [X] T128 Update `plugins/discourse-community-links/plugin.rb` with `Rails.application.config.filter_parameters` entries for `token`, `secret`, `signature`, and `fingerprint`, and check that no log line includes a fingerprint, secret or email (spec Assumptions)
- [X] T129 [P] Update `specs/001-community-links/research.md` R-02 and R-20 to state that the core SSRF change (T025) needs security review before merge, and list the core files it touches
- [X] T130 [P] Resolve the research VERIFY items R-04, R-06, R-08, R-09, R-11 and R-13 in `specs/001-community-links/research.md`, recording the outcome of each check
- [X] T131 Complete the translations in `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` for every new string (sentence case, placeholders)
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
- **D8 (secret encryption keys)**: Core configures no ActiveRecord encryption keys (R-06 VERIFY), so `plugins/discourse-community-links/plugin.rb` derives them from `Rails.application.key_generator`. Rotating `secret_key_base` makes stored link secrets unreadable, so this must be noted for operators.
- **D9 (bridge removed is terminal)**: The data-model state diagram has no exit from `removed` for bridges, so `CommunityLinks::Bridge` rejects it as `Link` does. Re-proposing a category creates a new row, which the partial unique index allows.
- **D10 (nullable secret and invite columns)**: `secret_current`, `secret_previous`, `invite_token_digest` and the profile version are nullable because they only exist after invite or accept. The data-model does not say so, but the handshake sequence in research R-06 requires it.
- **D11 (https address rule not in models)**: The data-model `Link` https rule depends on `FinalDestination` settings, so it belongs in the handshake services (T-handshake tasks), not in `CommunityLinks::Link`. The model enforces only length and uniqueness for `partner_address`.
- **D12 (migration mechanics)**: Migration timestamps 20261224100001 to 20261224100009 were hand-picked because the generator could not run here. Migrations use `[8.1]` to match `Gemfile.lock`, and create no foreign keys per the migration skill. Model `belongs_to` uses explicit `optional:` because core sets `belongs_to_required_by_default = false`.
- **D13 (link identifiers)**: The data model has no column for the handle each side issued (inbound lookup, `Link.handle` in the partner base controller) or for the partner-issued handle sent outbound (`Link.partner_link_handle` in `ProtocolClient.for_link` and the outbound job). Both are referenced in code but not created; a migration is needed before T042 can work. Not added here because migrations belong to the migration step.
- **D14 (bridge identifiers)**: Envelopes carry the receiving site's `Bridge` identifier in `bridge`, and the outbound job builds bridge endpoint paths from it. The proposing side must store the partner's bridge identifier, which the data model does not have. Same gap as D13.
- **D15 (encryption key timing)**: T022 moved the ActiveRecord key derivation from plugin activation to `after_initialize`. Activation runs in `config/application.rb` before `config/initializers/100-secret_token.rb` sets `secret_key_base`, and Rails memoizes the key generator on first use.
- **D16 (scoped allowance)**: T025 admits private addresses only for exact hostnames, keeps `blocked_ip_blocks` enforced, and applies to `FinalDestination#get` and `.with_allowed_hosts`. `FinalDestination#resolve` is not covered. A host that resolves to loopback or link-local addresses is admitted, the same trust as `allowed_internal_hosts`. Security review (T129) should decide whether to exclude those ranges.
- **D17 (outbound retries)**: 401, 403, 429 and 5xx retry on the backoff schedule. Other 4xx fail permanently, and `404 bridge_unknown` also marks the bridge removed. The body is stored as the exact JSON text, so retries send identical bytes under the same delivery identifier.
- **D18 (inbound apply)**: Held deliveries reschedule themselves every 30 seconds for up to 10 attempts, so T073 may be redundant. Applies are serialised per link with `DistributedMutex`. Handlers are called with `call(delivery:, envelope:)`.
- **D19 (route constraints)**: Every route is constrained on `community_links_enabled`, so a disabled plugin returns 404 and sends nothing. Routes are declared for every path the tasks name, and `Bridge::MarkRemovedByPartner` is called as `.call(params: { bridge_id: })`. T108 must accept that convention.
- **D20 (link and bridge identifiers, resolves D13 and D14)**: `community_links_links` gets `handle` and `partner_link_handle` (string(64), nullable), and `community_links_bridges` gets `partner_bridge_id` (bigint, nullable), added to the create migrations because the plugin is unreleased. One `handle` per link is shared by both sides: the inviter issues it, the accept response returns it, and the acceptor stores it as `handle` and `partner_link_handle`. Protocol 1 has no field for the acceptor to send its own handle, so two handles would need a contract change.
- **D21 (partner address while pending)**: `partner_address` is nullable and set only on accept, because the invite request carries a name and no address. Presence is validated once a link is `active`.
- **D22 (reused invite code)**: Consume clears `invite_token_digest` (data-model and T039), so a reused code returns `404 unknown_token`, not the `403 invite_used` in partner-protocol.md 1.2. The two documents conflict; contract owners should decide whether the digest is kept.
- **D23 (link limit lock)**: Invite and accept take `LOCK TABLE ... SHARE ROW EXCLUSIVE`, not a row lock, because a row lock cannot stop a concurrent insert from passing the count. Consume row-locks the invite (`FOR UPDATE`) so one code is consumed once.
- **D24 (acceptor checks before the partner call)**: Accept checks the address and the limit before calling the partner, and checks the limit again under the lock. This avoids consuming a partner's code that this site cannot store.
- **D25 (https rule location)**: `CommunityLinks::Address.normalize` accepts https, and http only in development. This applies the data-model rule in the handshake services, as D11 requires.
- **D26 (codes not in the contracts)**: Duplicate partner addresses return `409 already_linked` to the partner and `422 already_linked` to the admin. Malformed input returns `400 invalid_request`. The handshake endpoints return `429 rate_limited` above 20 requests per minute per IP. The contracts name none of these.
- **D27 (profile version)**: `profile_version` is the CRC32 of the public profile fields, masked to 31 bits. It changes when any field changes and fits the integer column, because no counter is stored.
- **D28 (inviter activation)**: The inviting link becomes `active` in the controller after the response body is built, so the secret is handed over before the link counts as active (contract 1.2).
- **D29 (admin UI paths)**: Plan.md places admin UI under `assets/javascripts/admin/`, so the components and route map are there. The route template must sit under `assets/javascripts/discourse/templates/` because Ember resolves routes only under `discourse/`. The adplugin-style `admin/assets/javascripts/` root loads only for admins. Moving the files there is a folder change if the team prefers it.
- **D30 (placeholder admin page)**: The admin page is the `community-links` plugin route with child `link-list`. Until US8 replaces it, it shows the invite and accept forms. The slug matches the admin path in `contracts/admin-api.md`.

---

- **D31 (proposal envelope)**: The `bridge_proposed` body is the contract 3.1 request plus `event`, `queued_at` (required by the delivery enqueue service) and `proposer_category_name` (needed for `remote_category_name`). Receivers ignore unknown fields, but the name is a new field for protocol owners to confirm.
- **D32 (remote proposer)**: The receiving side stores `proposed_by_id` as the system user, because the proposer is a user on another site and the column is not nullable.
- **D33 (accept order)**: Accept calls the partner's `POST /bridges/{id}/accept` before saving locally, as the handshake does, so a failed call changes nothing. A repeat accept for an active bridge succeeds, so a retry after a lost response works.
- **D34 (partner group gap)**: `Bridge` requires `partner_group_id` once active, so accept returns `422 invalid_bridge` until T085 sets it. The call site is the comment on `Bridge::Accept#activate_bridge`.
- **D35 (partner category names)**: The categories list sends the plain name with `parent_key`, not the "Parent › Child" form in contract 2.2, because a path would expose a private parent's name.
- **D36 (category keys)**: A category's partner key is its id as a string, so no mapping table is needed for the bridge's own category.
- **D37 (remote subcategory mapping)**: Mirrored subcategories map to partner keys through a `CategoryCustomField` (`community_links_remote_key`, value `<bridge id>:<partner key>`), because the data model has no mapping entity. Data-model owners should confirm.
- **D38 (nearest bridge)**: A category is covered by its nearest bridged ancestor (`CategoryScope.bridge_for`), and proposals check only the category itself, so a subcategory can be bridged on its own.
- **D39 (backfill origin marker)**: Backfill creates `MirroredTopic` rows with `origin_site` `local`, as data-model says, which conflicts with T063's "site's own address". T063 must choose one.
- **D40 (BuildPayload interface)**: Backfill calls `CommunityLinks::Outbound::BuildPayload.call(params: { mirrored_topic_id:, event: "backfill_topic" })` and reads `envelope:` (string keys, `bridge` as the partner bridge id, `topic_seq` assigned). T060 must provide it, so backfill raises NameError until then.
- **D41 (partner bridge id)**: The outbound job stores the partner's bridge id from the proposal response (`record_partner_bridge`), completing D14 for the proposing side.
- **D42 (refused proposals)**: A proposal the partner refuses (403 or 409) fails permanently and leaves the local bridge `proposed`, which blocks the category. The task list has no withdraw action, so this needs a follow-up.
- **D43 (panel errors)**: The category panel renders nothing on a load error, because `community_links_enabled` is not client-exposed and the connector cannot hide the panel while the plugin is off.
- **D44 (proposal modal)**: The proposal form opens in a `DModal`, because the outlet sits inside the category settings form and a nested `<form>` is invalid.
- **D45 (partner category access)**: Loading a partner's categories requires an administrator or a category moderator, because each call is an outbound request.
- **D46 (origin marker, resolves D39)**: The database keeps the `local` marker from data-model.md. The wire carries this site's own address as `origin.site`, and inbound lookup maps that address back to `local`, so each site stores the origin under the address the other site knows.
- **D47 (topic_seq scope)**: `topic_seq` is the sending site's counter for the topic (`MirroredTopic.outbound_seq`). The receiver checks it against `origin_seq`, its last applied number from that partner. One shared counter cannot cover replies written on the other site, so R-08's "origin sequence" is read this way.
- **D48 (qualified identifiers)**: Post references (`origin_post_id`, `origin_parent_post_id`) and category keys on the wire are `<site address>|<id>`, because both sites number posts and categories from 1. `Bridge.remote_category_key` and the `<bridge id>:<key>` mirror mapping keep the partner's plain id. `EnsureRemoteChild` accepts the qualified form, which narrows D36 and D37 to stored values.
- **D49 (events subscribed)**: `topic_created` is subscribed in addition to the T062 list, because it is the only event that carries a new topic. `topic_status_updated` covers closed, so `topic_closed` is not subscribed (it would send the change twice). `post_moved` is not subscribed, because protocol 1 has no event for moving posts. `topic_trashed` and `topic_recovered` are carried by the first post's `post_deleted` and `post_recovered`, because protocol 1 has no topic-level delete.
- **D50 (inbound author placeholder)**: Until T075 and T076 land, inbound posts are credited to `Discourse.system_user` with `author_kind` `local`. Outbound authors are built in `Payload::Snapshot.author` from `Fingerprint.for_email`, not from `EmailFingerprint`. T078 should take over both sides.
- **D51 (delivery response)**: `POST /deliveries` answers `202 {status: "queued"}` for a new delivery and `200 {status: "duplicate"}` for a repeat, because application runs in the apply job. `held` and `failed` cannot be returned synchronously, so the contract's `202 held` and `422` responses are not produced. The outcome is recorded on the delivery for US8. Protocol owners should confirm.
- **D52 (T073 and D18)**: Held deliveries keep rescheduling themselves (D18). T073 is a scheduled sweeper that re-enqueues held inbound deliveries whose next attempt is more than 2 minutes overdue, which happens only when a retry job was lost. It lives in `app/jobs/scheduled/`, where scheduled jobs are discovered.
- **D53 (apply job fixes)**: `execute` skipped `held` deliveries, so self-rescheduled retries were dropped. It now processes them. A send-only bridge refuses inbound changes. Handler reasons map to hold (`parent_not_found`), refuse (`topic_already_mirrored`, `post_already_mirrored`) or fail.
- **D54 (backfill opening)**: `backfill_topic` is applied by the same handler as `topic_created`, because the job already treats it as an opening event and the handler needs the posts list anyway.
- **D55 (mapped topics after a move out)**: Mapped topics keep syncing after they leave the bridged tree, so replies from either site still reach the same conversation (FR-021). A topic that was never mirrored is not mirrored when moved into the tree; backfill is the only way one enters.
- **D56 (edit fields)**: For the first post, title, tags and the in-tree category are sent on every edit, not only when changed. The contract says "only when changed". Re-sending is idempotent on the receiver and avoids tracking changes across revisor callbacks.
- **D57 (deletions)**: Inbound deletes use the soft path, so recovery restores the post. A hard delete on the origin is not sent, because the row is gone when the capture runs.
- **D58 (model additions)**: `Bridge#sending?` holds the one rule for paused, receive-only and removed links. `MirroredTopic` gains `belongs_to :topic`, which the capture and apply services use.
- **D59 (user creation)**: No separate `user_created` subscriber. A new account is saved with its primary `UserEmail`, so the `UserEmail` after-save callback in `plugin.rb` covers creation and primary-email changes.
- **D60 (stale fingerprint rows)**: `RefreshFingerprint` deletes another user's row for the same fingerprint, because core keeps addresses unique, so that row is stale and must not block the current holder.
- **D61 (partner avatars)**: T077 leaves `partner_avatar_url` unchanged until the media fetch (T095) exists. Storing the partner's URL directly would have browsers load an unvetted host.
- **D62 (outbound identity for remote authors)**: A remote-author user is sent with the partner's recorded identity and no fingerprint, because this site's user id means nothing to the partner.
- **D63 (fingerprint rows on demand)**: An author sent outbound gets its missing `EmailFingerprint` row created then. No backfill exists, so local accounts that have neither posted outbound nor changed email cannot match inbound posts (FR-027). A backfill task is needed before release.
- **D64 (fixed failure reasons)**: Author resolution failures reach `Delivery.last_error` as fixed strings, because the contract error text echoes the author, including its fingerprint.
- **D65 (origin label cost)**: `community_links_origin_label` is translated on the server and costs one query per post in topic views. Preloading it with the topic view is a candidate if topic pages slow down.
- **D66 (fingerprints after user deletion)**: Rows are not removed when a user is destroyed, because no task covers it. They hold only a hash, and matching ignores inactive or deleted accounts.
- **D67 (placeholder fingerprints)**: Remote-author users also get a fingerprint row from the placeholder address. It can never equal a partner's fingerprint, so no special case is added.
- **D68 (partner group before activation, resolves D34)**: `Bridge::Accept` provisions the partner-moderators group and sets the active status in one transaction, after the partner call, so an active bridge always has its group. The group comes from `Groups::Create` with the system guardian and no owner or member names. The `Group` model has no owner validation (R-11 VERIFY), so the group is valid with no owners. The name `partner-mods-<bridge id>` must fit `max_username_length`, which is 20 by default.
- **D69 (moderation attribution)**: `moderation_action` is sent only for enabling changes (close, pin, unlist) and for post delete and recover. Disabling a status is not attributed, and neither is a topic-level trash or recover, because `topic_trashed` carries no user. The first post's own event still carries those changes. Moves are not sent as `moderation_action` because `topic_moved` already carries them, so a received `move` fails as unsupported.
- **D70 (review key, resolves R-12 VERIFY)**: A review item is keyed by its flagged post, `<site>|post:<id>`, on the site that holds the post. `ReviewableFlaggedPost` keeps one item per post, and `flag_created` fires before its reviewable exists, so the key is taken from the post. A receiver stores the partner's key on its `ReviewMirror`. A resolution finds a key naming this site as a flagged post and any other key through the mirror row.
- **D71 (flag reason)**: `PostAction` does not store the flag's free text, so `flag_created` sends `reason` as null. Protocol owners should confirm null is acceptable.
- **D72 (moderation actor)**: A partner moderation action is credited to the matched local account, or to the system user with the partner username in the staff log. Remote-author users are never credited, because they cannot moderate.
- **D73 (partner moderator wiring)**: `CreateMirroredPost` and `ApplyTopicCreated` set `MirroredPost.partner_moderator` from the author and run `Moderation::SyncMembership` for each post. A failed sync does not refuse the post. Earlier phases had hard-coded `false`.
- **D74 (matched account lookup)**: `EmailFingerprint.matched_user` holds the active, approved, unsuspended match. `Author::Resolve` uses it, so the moderation and flag paths match the same accounts as posts.
- **D75 (repeat flags)**: A flag on a post whose review item is pending adds nothing. After a resolution, a new flag reopens the item and relinks its mirror. A flag type this site does not define fails the delivery instead of being scored as a guess.
- **D76 (media runs inline)**: T098 needs the copies before the post is cooked, so the media job runs inline from the handlers through `execute(delivery_id:)` and returns per-file results with the upload. `Media::Fetch` does the fetch; the job is the T096 media step.
- **D77 (upload in use, T095)**: `register_upload_in_use` is not called per file. It only registers a plugin callback, which cleanup consults for uploads with no `UploadReference`. Cleanup skips referenced uploads, and saving the post with the short URL links it (`PostCreator` calls `link_post_uploads`), so the one-hour grace period covers the gap.
- **D78 (media note survives apply)**: The apply job clears only a stale hold reason before the handler and no longer clears `last_error` on success, so a media note survives. This changes earlier-phase code.
- **D79 (media in POST /deliveries)**: Application runs after the response (D51), so the response marks non-allowlisted files `failed` with `host_not_allowed` and the rest `queued`. Final per-file outcomes are only on the delivery. Protocol owners should confirm `queued`.
- **D80 (copy limits)**: `Media::Fetch` copies at most 20 files per delivery, and the rest report `fetch_failed`. Core still enforces `max_image_size_kb` and `max_attachment_size_kb` (10 MB by default), so a file under the plugin limit can still fail as `fetch_failed`. Product should decide whether the plugin limit should lift these.
- **D81 (T100 not wired)**: `Outbound::AttachInlineFiles` exists but no capture calls it, so T100 stays open. Copies carry the partner's origin, so they are never inlined. `Upload.origin` is also set for hotlinked images, so wiring needs a copy marker before it can run.
- **D82 (partner avatars, amends D61)**: `Author::UpdateRemoteProfile` copies a changed partner avatar through `Media::Fetch` and sets the copy as the user's avatar. The partner URL is stored for change detection and the outbound `avatar_url`. A failed copy keeps the old avatar and records the new URL, so the copy is not retried on every post.
- **D83 (fetch targets)**: Only image and attachment Markdown syntax and the envelope `attachments` list are fetched, so ordinary links to partner pages are never downloaded. An attachment not referenced in the raw is copied but not linked, and cleanup removes it after the grace period.
- **D84 (profile refresh)**: `Profile::Refresh` keeps only sanitized public fields, with file hosts lowercased and checked as hostnames (max 20), and merges them into the cached payload so cached categories survive.
- **D85 (status notices keep their bridge)**: `bridge_paused`, `bridge_resumed` and `bridge_removed` deliveries keep `bridge_id`, and the deliver job now sends them while the bridge is paused or removed. Without that, the pause or removal notice would be held or cancelled by its own bridge. This changes earlier-phase code.
- **D86 (grace applies, earlier-phase change)**: The apply job refused every delivery once its link or bridge was removed. It now applies deliveries queued before `Link.removed_at` (FR-047) and refuses later ones. This changes earlier-phase code.
- **D87 (post permission hook)**: Core has no plugin modifier for post creation, and `add_to_class` replaces a method rather than wrapping it. T112 therefore prepends `CommunityLinks::GuardianExtensions` onto `Guardian#can_create_post_on_topic?`, which `PostCreator` checks. Inbound applies (`EchoGuard` active) are exempt, so grace-period replies still apply.
- **D88 (admin link removal)**: The admin contract's `DELETE .../links/:id` had no action, so `Admin::CommunityLinks::LinksController#destroy` calls `Link::Remove`. This was not in the task list.
- **D89 (deleted category)**: A category's row is gone when its `category_destroyed` event fires, so `Bridge::Remove` takes an optional category. The hook runs it as the system user, which is an admin.
- **D90 (resume re-enqueues)**: Jobs return without acting while a bridge is paused, so resume, and the partner's `active` status, re-enqueue held work through `Bridge::ResendQueued`.
- **D91 (shared expiry)**: `Delivery::ExpireStale` serves both the hourly sweep (T105) and resume (T104). It notifies every site administrator, because the spec names only "the administrator".
- **D92 (topic notice placement)**: Core has no topic notice outlet, so the notice uses `topic-above-post-stream`. It shows only on topics whose link is removed, and `shared_until` is the removal date.
- **D93 (partner's removal time)**: A received removal stores the partner's `removed_at`, so the 72-hour grace window runs on the clock that queued the partner's last changes.
- **D94 (pending link removal)**: Removing a pending link sends no notice, because it has no partner address (D21). Partner-side removal notices for an already removed link return success, so a retry does not fail.
- **D95 (no notice for proposals without a partner id)**: Removing a bridge whose partner identifier is unknown stops it locally and sends no notice, because the partner cannot be addressed.
- **D96 (order of resent work)**: Resent deliveries start in queue order, but jobs can run concurrently. The partner orders content by `topic_seq` (D47).
- **D97 (rotation exchange, amends D3)**: The rotation notice is sent synchronously with the old secret, and the sender stores its new secret only after the partner answers `200`. A queued notice would be signed with whichever secret is current at send time and would keep the new secret in a `Delivery` body.
- **D98 (rotation errors)**: A rotation the partner refuses returns `422 partner_refused`, and an unreachable partner returns `422 partner_unreachable`, both existing messages. The contracts define no rotation codes.
- **D99 (rotation lock)**: `Link::RotateSecret` runs the partner call and the local switch under the per-link lock, so two rotations cannot tell the partner different secrets.
- **D100 (resume is logged, T126 gap)**: `Bridge::Resume` writes `community_link_bridge_resumed`, because the admin contract requires every state change to be logged. The data-model type list is updated to match.
- **D101 (activity counts)**: `outbound` and `inbound` count applied changes, `failed` counts `failed` and `refused` in both directions, and each day is grouped by `queued_at` in UTC. Days with no deliveries are omitted, and the failures list is capped at the 100 most recent.
- **D102 (activity window)**: The default window is the last 30 days inclusive, matching the retention. A `to` before `from` returns `422 invalid_request`.
- **D103 (median)**: The median uses `percentile_cont` over applied deliveries in both directions, rounded to two decimals.
- **D104 (bridge count)**: `bridge_count` counts bridges that are not removed, so proposed, active and paused bridges all count.
- **D105 (detail and activity in place)**: The link detail and activity views render inside the link list route rather than as their own routes. The API has no single-link read endpoint, so a route would need its own loader. Revisit if deep links are wanted.
- **D106 (list header)**: The list uses `DPageSubheader`, not `DPageHeader`, because the plugin show wrapper already renders the page header (`admin-plugin-config-page.gjs`).
- **D107 (dialog copy)**: Confirmation messages omit the partner title, because the core dialog renders `message` as trusted HTML.
- **D108 (empty list query)**: `Link::List` uses an optional model step, because model steps treat an empty relation as not found.
- **D109 (shared admin error helper)**: `render_error` moved from `Admin::CommunityLinks::LinksController` to its base controller, so the activity controller can use it too.
- **D110 (outbound order, amends T035 and T060 to T065)**: The deliver job defers a change while an earlier change for the same bridge and origin topic is queued, or sending for under 5 minutes, and rechecks after 10 seconds or the blocker's next attempt. `Delivery.topic_seq` and a new `origin_topic_id` column (added to the create migration, as D20 did) are now set at enqueue, because nothing set them before. A deferral is not an attempt, so the retry and cap rules are unchanged. Residual: a change whose number is assigned but not yet enqueued can be overtaken, because `BuildPayload` and `Enqueue` run in separate transactions.
- **D111 (fingerprint backfill, resolves D63)**: Chose a switch-on hook (`on_enabled_change` in `plugin.rb`) over a migration, because migrations must not call application code and boot must not run it. Switching the plugin on enqueues `community_links_backfill_fingerprints`, which refreshes the primary-email fingerprint of each real, activated, approved, unsuspended user with `find_each`. Each switch-on reruns it, and the refresh is idempotent.
- **D112 (inline files, completes T100, resolves D81)**: `Media::Fetch` marks each upload it copies with a `PluginStore` row (`copied_upload:<id>`), the copy marker, and `AttachInlineFiles` sends bytes only for marked uploads whose origin the link does not serve, within the size limit. The envelope gains `data.attachments` (`post.attachments` on `post_created`) only when files exist, and `url` is made absolute. The copy runs inside the capture request, so a large file delays the local response. The receiver does not read `inline_base64` yet, so FR-037 is incomplete on the receiving side.
- **D113 (received move, resolves the D69 gap)**: `move` is applied by `Inbound::ApplyTopicMoved`, so it reuses the topic_moved rules (a move within the bridged tree uses `Topic#change_category_to_id`, and a move out only records). `TopicMover` does not exist in core, so this is the move service. The contract's `moderation_action` has no destination field, so a `move` without `category_key` is logged and not moved. Protocol owners should confirm whether `move` needs `category_key`.
- **D114 (upload registration, rechecks D77)**: Keeps D77. `PostCreator` calls `link_post_uploads` inside its creation transaction, which creates the `UploadReference` that cleanup checks, and cleanup skips uploads younger than the grace period (at least 1 hour). `register_upload_in_use` covers references core cannot see, so no per-file call is needed.
- **D115 (partner group on the proposing side, checks D68 and T053 and T085)**: `ReceiveAccept` now provisions the partner-moderators group and activates in one transaction, as `Accept` does. Before, activation failed validation (active requires `partner_group_id`) after the partner had already accepted, so the proposing side stayed proposed. `Accept` was already atomic, because an invalid save in a model step fails and rolls back the transaction.

- **D116 (outbound files move to the send, fix A, amends D112)**: The capture path no longer calls `AttachInlineFiles`, so a post request does not read or encode files. The deliver job attaches them after the claim and before the send, for `post_created` (`data.post.attachments`) and `post_edited` (`data.attachments`) only. The body is saved before the first send, and the `attachments` key marks it as done, so retries send the same bytes. The envelope shape and the size limit are unchanged. Not run here.
- **D117 (inline bytes are stored, fix B, completes the receive side of FR-037)**: `Media::Fetch` takes `inline_files`, keyed by URL, and stores those bytes instead of fetching them. The job passes `RewriteMedia.inline_files`, so `apply_topic_created`, `apply_post_created` and `apply_post_edited` get the behaviour through the media step without edits. The size is checked on the base64 length before decoding and on the decoded length. A `sha256` that does not match fails the file with `fetch_failed`, and an oversize file fails with `too_large`. The host allowlist still applies. Not run here.
- **D118 (purge, T127)**: Deliveries older than 30 days by `created_at` are removed with `in_batches(of: 1000).delete_all`. `secret_previous` is cleared once `secret_rotated_at` is over 24 hours old, and the timestamp is kept as a record. The job runs daily and returns early while the plugin is off.
- **D119 (log hygiene, T128)**: `token`, `secret`, `signature` and `fingerprint` are added to `filter_parameters` inside `after_initialize`, as `discourse-workflows` does. Core already filters `token` and `secret`. A search of the plugin's `app`, `lib`, `plugin.rb` and jobs found no logger call and no interpolation of a secret, signature, fingerprint or email. The only logged exceptions are `Discourse.warn_exception` calls, and the protocol client's messages are fixed strings. No code change was needed beyond the filters. Read only; not run.
- **D120 (partly fixed: closed and archived replies apply, slow mode still open)**: Fixed for closed and archived topics. `CreateMirroredPost` now runs `ensure_author_can_reply` before the create. It checks `can_see?` and `can_create_post?` as the remote author or matched user, which keeps category permissions (FR-024), and then passes `skip_guardian: true` to `PostCreator`. That skips the `can_create?` check, which holds the closed and archived rule. Still open: `PostCreator#valid?` runs `guardian.affected_by_slow_mode?` before any skip option is read, and no option skips it, so a mirrored reply in slow mode is still refused. Fixing it needs a core change, such as a `skip_slow_mode` option, and owner sign-off. Recorded in research R-09.
- **D121 (no in-use callback, corrects D77 and D114)**: `register_upload_in_use` is not called anywhere in the plugin, so the callback that D77 and D114 describe does not exist. Copied files are protected only by core's upload references (created by `PostCreator`) and the one-hour grace period. Owners should decide whether a callback is still wanted. Recorded in research R-13.
- **D122 (locale fixes, T131)**: The two notification strings (`bridge_proposed`, `changes_not_sent`) moved from `js.community_links.notifications` to `js.notification.community_links.notifications`, because core's custom notification type looks up `notification.${data.message}` (`frontend/discourse/app/lib/notification-types/custom.js`). Under the old path both would have shown as missing. A key scan of the plugin's Ruby and JS found every literal key in the two locale files, and every client leaf has a use. No key was removed, because none was unused. Dynamic keys (`community_links.errors.<code>`) were checked against the codes that reach `refuse` and `render_error`. The codes that reach a user-facing response all have keys. The `base_controller` protocol messages stay English literals because partners read them, not users. The activity page shows `last_error` diagnostics as internal English codes, which is untranslated and needs a mapping if translators must cover it. Python `yaml` is not installed and no YAML parser is on disk, so the files were checked with an indentation-based script, not a real parser. Parsing is unverified.
- **D123 (manual lint only, T132, left unchecked)**: `bin/lint` was not run, because Ruby and `node_modules` are not installed. A manual pass wrapped the Ruby code lines longer than 100 columns, and re-wrapped over-long comment lines in about 40 plugin files. The re-wrap also reflowed some existing comment blocks, which is whitespace-only churn in earlier-phase files. The Ruby files all start with `# frozen_string_literal: true`. No trailing whitespace or tabs were found. The long JS lines are import paths, which prettier does not break. Template attribute ordering was not re-audited. Real lint is still required before hand-off.
- **D124 (plugin is gitignored, blocker for commit)**: The root `.gitignore` ignores `/plugins/*` and allowlists bundled plugins by name, and `discourse-community-links` is not on that list. `git status` therefore does not show the plugin, and a commit would drop it. A line `!/plugins/discourse-community-links` is needed, or the owners must decide otherwise. Not changed here, because the repo configuration is outside this phase.
- **D125 (security review, T129)**: The core change is not ready to merge until a security reviewer has signed it off. R-02 and R-20 list the four core files and the open points from D16.
- **D126 (manual validation not run, T133, left unchecked)**: The two-site run of quickstart scenarios 1 to 8 was not done, because this sandbox has no Ruby, Postgres, Redis or second site. A results section in `quickstart.md` says which scenarios can be checked by reading, and what a real run needs.

## Notes

- [P] tasks = different files, no dependency on an incomplete task
- [Story] label maps a task to a user story for traceability
- Each user story phase is an independently testable increment
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently

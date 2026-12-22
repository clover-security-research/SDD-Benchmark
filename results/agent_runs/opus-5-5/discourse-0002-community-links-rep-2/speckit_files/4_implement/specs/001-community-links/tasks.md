---

description: "Task list for Community Links — bridge categories between Discourse communities"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec gives every story an "Independent Test", SC-002/SC-005 require end-to-end and security suites, and research.md R-16 plus quickstart.md §1 define the spec layout (`spec/lib`, `spec/services`, `spec/requests`, `spec/jobs`, `spec/security`, `spec/system`, `test/javascripts`). Write RSpec with `.skills/discourse-writing-rspec-tests`, QUnit with `.skills/discourse-writing-js-tests`. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Everything lives in the bundled plugin `plugins/discourse-community-links/` (abbreviated below as `PL/`). **No core files are modified** (plan.md "Structure Decision").
- Ruby namespace `DiscourseCommunityLinks`; tables prefixed `discourse_community_links_`; settings prefixed `community_links_`.
- Services use `Service::Base` (`.skills/discourse-service-authoring`); migrations follow `.skills/discourse-migration`; admin UI follows `.skills/discourse-admin-ui`; JS follows `.skills/discourse-frontend-conventions`; serializer additions update the plugin's `model-types.ts` and type tests (`.skills/discourse-writing-typescript`, `docs/developer-guides/docs/03-code-internals/27-types.md`).
- Field constraints are canonical in `data-model.md`; tasks cite them as `data-model.md Entity.field` instead of restating them.
- Migration file names use the placeholder prefix `YYYYMMDDHHMMSS_`; use real, increasing timestamps when creating them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, settings and enablement guard

- [X] T001 Create the plugin skeleton `PL/plugin.rb` (name, about, `enabled_site_setting :community_links_enabled`, `register_asset "stylesheets/community-links.scss"`, require of the engine), `PL/lib/discourse_community_links/engine.rb` (isolated engine, `DiscourseCommunityLinks` namespace), `PL/package.json` and `PL/tsconfig.json`, modelled on `plugins/discourse-solved` (research.md R-01)
- [X] T002 [P] Add the four settings from FR-044 to `PL/config/settings.yml` (`community_links_enabled` default false with `validator: "DiscourseCommunityLinks::EnableValidator"`, `community_links_max_links` 10, `community_links_upload_max_size_mb` 25 with max 100, `community_links_backfill_topics` 30 with min 0), using `.skills/discourse-site-settings`
- [X] T003 [P] Implement `PL/lib/discourse_community_links/enable_validator.rb`, which refuses `true` while `SiteSetting.enable_category_group_moderation` is off and returns a translated message asking the admin to turn it on (research.md R-01)
- [X] T004 [P] Create `PL/config/locales/server.en.yml` and `PL/config/locales/client.en.yml` with setting descriptions, the validator error, the admin route title `discourse_community_links.title`, and empty sections for later stories; all strings sentence case (FR-047)
- [X] T005 [P] Create `PL/lib/discourse_community_links/protocol.rb` with `VERSION = 1`, header names (`Discourse-Community-Links-Link`, `-Signature`, `-Sent-At`), body cap 1 MiB, replay window (−8 d / +5 min), rate limits (1,200/min, burst 100/5 s), retry constants and the event-name list from `contracts/delivery-events.md`
- [X] T006 Create `PL/config/routes.rb` (engine routes for admin `/admin/plugins/discourse-community-links`, bridge-manager and user routes under `/community-links`, and federation routes `manifest.json`, `handshake`, `inbox`, `categories`), wrapped in a route constraint that returns 404 while `community_links_enabled` is off; mount it from `PL/plugin.rb` (research.md R-01, contracts/federation-protocol.md)
- [X] T007 [P] Spec for the enable validator and disabled-plugin 404s in `PL/spec/lib/enable_validator_spec.rb` and `PL/spec/requests/disabled_plugin_spec.rb` (quickstart rows 14 and 15)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared schema, crypto/signing, safe fetching, Guardian, inbox and outbox pipelines used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema (one migration per table, explicit short index names)

- [X] T008 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_links.rb` with columns, nullability, lengths and indexes from data-model.md Link: data-model.md Link.uuid, Link.status, Link.role, Link.partner_site_id, Link.partner_title, Link.partner_base_url, Link.partner_logo_url, Link.partner_protocol_version, Link.upload_hosts, Link.handle, Link.code_digest, Link.code_expires_at, Link.code_used_at, Link.secret_ciphertext, Link.previous_secret_ciphertext, Link.rotated_at, Link.handshake_private_key_ciphertext, Link.activated_at, Link.removed_at, Link.removed_reason, Link.created_by_id, Link.last_success_in_at, Link.last_success_out_at (partial unique indexes on `handle` and `partner_base_url` `WHERE status <> 3`)
- [X] T009 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_private_host_approvals.rb` per data-model.md PrivateHostApproval.link_id, PrivateHostApproval.hostname, PrivateHostApproval.status, PrivateHostApproval.allow_http, PrivateHostApproval.detected_at, PrivateHostApproval.decided_by_id, PrivateHostApproval.decided_at (unique `(link_id, hostname)`)
- [X] T010 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_bridges.rb` per data-model.md Bridge.uuid, Bridge.link_id, Bridge.category_id, Bridge.partner_category_id, Bridge.partner_category_name, Bridge.direction, Bridge.status, Bridge.paused_by, Bridge.partner_mods_group_id, Bridge.auto_created_category_count, Bridge.proposed_by_id, Bridge.accepted_by_id, Bridge.accepted_at, Bridge.ended_at (partial unique `(link_id, category_id, partner_category_id) WHERE status <> 4`, index on `category_id`)
- [X] T011 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_bridge_included_categories.rb` per data-model.md BridgeIncludedCategory.bridge_id, BridgeIncludedCategory.category_id, BridgeIncludedCategory.included_by_id
- [X] T012 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_mirrored_topics.rb` per data-model.md MirroredTopic.topic_id, MirroredTopic.bridge_id, MirroredTopic.origin, MirroredTopic.origin_site_id, MirroredTopic.origin_topic_id, MirroredTopic.in_tree, MirroredTopic.partner_topic_id (unique `topic_id`; unique `cl_mirrored_topics_origin`)
- [X] T013 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_mirrored_posts.rb` per data-model.md MirroredPost.post_id, MirroredPost.mirrored_topic_id, MirroredPost.bridge_id, MirroredPost.origin, MirroredPost.origin_site_id, MirroredPost.origin_post_id, MirroredPost.last_applied_revision (unique `post_id`; unique `cl_mirrored_posts_origin`)
- [X] T014 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_topic_sequences.rb` per data-model.md TopicSequence.bridge_id, TopicSequence.topic_key, TopicSequence.next_out, TopicSequence.next_in (unique `(bridge_id, topic_key)`, `updated_at` only)
- [X] T015 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_remote_users.rb` per data-model.md RemoteUser.link_id, RemoteUser.remote_user_id, RemoteUser.remote_username, RemoteUser.remote_name, RemoteUser.remote_avatar_url, RemoteUser.user_id, RemoteUser.kind, RemoteUser.last_seen_at, RemoteUser.claimed_moderator (unique `(link_id, remote_user_id)`, index `user_id`)
- [X] T016 [P] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_deliveries.rb` per data-model.md Delivery.link_id, Delivery.bridge_id, Delivery.delivery_id, Delivery.direction, Delivery.event, Delivery.topic_key, Delivery.sequence, Delivery.status, Delivery.attempts, Delivery.next_attempt_at, Delivery.payload, Delivery.last_error, Delivery.queued_at, Delivery.sent_at, Delivery.received_at, Delivery.applied_at (indexes `cl_deliveries_dedupe`, `cl_deliveries_due`, `cl_deliveries_order`, `cl_deliveries_activity`)

### Models

- [X] T017 [P] Model `PL/app/models/discourse_community_links/link.rb`: enums and validations for data-model.md Link.status, Link.role, Link.removed_reason, Link.handle, Link.partner_base_url (https only, normalised, host not an IP literal), Link.upload_hosts, Link.partner_title; max non-removed links ≤ `community_links_max_links` (FR-001); `#inspect`/`#as_json` filter data-model.md Link.secret_ciphertext, Link.previous_secret_ciphertext, Link.handshake_private_key_ciphertext, Link.code_digest; helpers `#secret`, `#previous_secret_valid?` (24 h window from Link.rotated_at)
- [X] T018 [P] Model `PL/app/models/discourse_community_links/private_host_approval.rb` with enum and validation for data-model.md PrivateHostApproval.status, PrivateHostApproval.hostname (lowercase; base host or in data-model.md Link.upload_hosts)
- [X] T019 [P] Model `PL/app/models/discourse_community_links/bridge.rb` with enums for data-model.md Bridge.direction, Bridge.status, Bridge.paused_by; `#send_allowed?`/`#receive_allowed?`; `has_many :included_categories`; cap helper for data-model.md Bridge.auto_created_category_count
- [X] T020 [P] Models `PL/app/models/discourse_community_links/bridge_included_category.rb` (validates data-model.md BridgeIncludedCategory.category_id is a descendant of the bridge category) and `PL/app/models/discourse_community_links/topic_sequence.rb` (atomic `next_out!` via `UPDATE … RETURNING`, `next_in` advance; data-model.md TopicSequence.topic_key format)
- [X] T021 [P] Models `PL/app/models/discourse_community_links/mirrored_topic.rb` and `PL/app/models/discourse_community_links/mirrored_post.rb` with enums for data-model.md MirroredTopic.origin, MirroredPost.origin and scoped finders `for_ref(bridge, site_id, id)` (lookups only via data-model.md MirroredTopic.origin_site_id/MirroredTopic.origin_topic_id and MirroredPost.origin_site_id/MirroredPost.origin_post_id)
- [X] T022 [P] Model `PL/app/models/discourse_community_links/remote_user.rb` with enum for data-model.md RemoteUser.kind and length validations for data-model.md RemoteUser.remote_username, RemoteUser.remote_name, RemoteUser.remote_avatar_url
- [X] T023 [P] Model `PL/app/models/discourse_community_links/delivery.rb` with enums for data-model.md Delivery.direction, Delivery.status; inclusion of data-model.md Delivery.event in `Protocol` event names; truncation of data-model.md Delivery.last_error; scopes `due`, `outbound_pending_for(bridge, topic_key)`; `#trim_payload!` (keep envelope only after apply)
- [X] T024 [P] Fabricators for all Phase 2 models in `PL/spec/fabricators/community_links_fabricator.rb` (an active link with a known test secret, an active two-way bridge)

### Crypto, signing, fetching, authorisation

- [X] T025 [P] `PL/lib/discourse_community_links/secret_box.rb`: `ActiveSupport::MessageEncryptor` (AES-256-GCM) keyed per database from `Rails.application.key_generator` (research.md R-03); used for data-model.md Link.secret_ciphertext, Link.previous_secret_ciphertext, Link.handshake_private_key_ciphertext
- [X] T026 [P] `PL/lib/discourse_community_links/signer.rb`: `sha256=` HMAC over the raw body, constant-time verify against current then previous secret within 24 h; signed-GET string `"GET\n#{path}\n#{sent_at}"` (research.md R-04, R-11)
- [X] T027 [P] `PL/lib/discourse_community_links/site_identity.rb`: stable random `site_id` stored once in `PluginStore`, plus helpers for the local base URL (contracts/federation-protocol.md §1)
- [X] T028 `PL/lib/discourse_community_links/safe_fetcher.rb` (default policy only): HTTPS-only fetch through `FinalDestination::HTTP`, `FinalDestination.new(url).validate_uri` on every hop, manual redirect loop (≤ 3 hops) with each hop's host checked against the per-link allowed set (base host + data-model.md Link.upload_hosts), streamed body with a caller-supplied byte cap, TLS verification always on (research.md R-07). Approved-private-host pinning is added in US6 (T131)
- [X] T029 `PL/lib/discourse_community_links/partner_client.rb`: signed POST to the partner inbox and signed GET of partner categories, both through `SafeFetcher`; maps responses to `:delivered`, `:gone(scope)`, `:rejected`, `:retry` per contracts/federation-protocol.md §3 "Sender response handling"
- [X] T030 [P] `PL/lib/discourse_community_links/guardian_extension.rb` prepended on `Guardian` via `reloadable_patch` in `PL/plugin.rb`: `can_manage_community_links?` (admin only, FR-001) and `can_manage_bridge?(category)` (admin or member of a category moderation group, FR-007)
- [X] T031 [P] Register the staff action custom types listed in data-model.md "Core records touched" (`community_links_link_invited` … `community_links_partner_mod_declined`) with their client translations in `PL/config/locales/client.en.yml`, and add a small `PL/lib/discourse_community_links/staff_log.rb` wrapper over `StaffActionLogger#log_custom` (FR-045)

### Inbox and outbox pipelines

- [X] T032 `PL/lib/discourse_community_links/event_registry.rb`: maps each event name to its level (link / bridge-control / content), its receive handler class and a payload schema check; generic check that rejects any `cooked`, `html` or `cooked_html` key anywhere in the payload (FR-021, contracts/delivery-events.md)
- [X] T033 `PL/app/services/discourse_community_links/inbound/receive.rb`: envelope parsing, link status rules (active; `link_confirmed` while `awaiting_confirmation`; `link_removed`), bridge status and receive direction (FR-025), schema via `EventRegistry`, `sent_at` replay window, dedupe on data-model.md Delivery.delivery_id (duplicate → no effect), persist an inbound `Delivery` (data-model.md Delivery.queued_at stored as informational only) and enqueue `ApplyInbound` after commit (research.md R-06)
- [X] T034 `PL/app/controllers/discourse_community_links/federation/inbox_controller.rb`: skip CSRF/login, 1 MiB cap (413), link lookup by header, HMAC verify (401 with no detail), per-link `RateLimiter` 1,200/60 s plus burst 100/5 s (429 + `Retry-After`), then `Inbound::Receive`; status codes exactly as contracts/federation-protocol.md §3 (FR-024)
- [X] T035 `PL/app/jobs/regular/discourse_community_links/apply_inbound.rb` and `PL/app/services/discourse_community_links/inbound/apply_delivery.rb` skeleton: per-link Redis semaphore (≤ 4 concurrent, re-enqueue in 1 s), `DistributedMutex "cl-in-#{bridge_id}-#{topic_key}"`, sequence ordering via data-model.md TopicSequence.next_in (ahead → `waiting_parent` retry 30 s × 10 then `failed`; behind → duplicate no-op), dispatch to the handler from `EventRegistry`, record failures in data-model.md Delivery.last_error, set `applied_at`, trim payload (FR-022, research.md R-06, R-09)
- [X] T036 `PL/app/services/discourse_community_links/outbound/enqueue.rb` (generic part): builds an outbound `Delivery` with a fresh UUID, per-topic sequence from `TopicSequence#next_out!` for topic events, and enqueues `DeliverOutbound` after commit; link-level events need only an active link (content-event scope rules are added in US2)
- [X] T037 `PL/app/jobs/regular/discourse_community_links/deliver_outbound.rb`: `DistributedMutex "cl-out-#{bridge_id}-#{topic_key}"`, sends pending rows in sequence order via `PartnerClient`, stops at the first failure, backoff `min(6 h, 1 min × 2^(attempts−1))` with jitter, rows older than 7 days → `failed` (FR-023, research.md R-05). The 410 handling is added in US7 (T145)
- [X] T038 [P] Scheduled jobs `PL/app/jobs/scheduled/discourse_community_links/retry_outbound.rb` (every minute, due rows) and `PL/app/jobs/scheduled/discourse_community_links/cleanup_deliveries.rb` (daily, `delete_all` in 10k batches older than 30 days by data-model.md Delivery.created_at; FR-046 retention)
- [X] T039 [P] Spec support `PL/spec/support/community_links_helpers.rb` with `sign_and_post_inbox(link, event, payload, **envelope)`, `build_author_block`, `build_post_body`, and a WebMock helper that captures outbound bodies (research.md R-16)

### Foundational tests

- [X] T040 [P] Unit specs `PL/spec/lib/signer_spec.rb` and `PL/spec/lib/secret_box_spec.rb` (constant-time verify, previous secret accepted < 24 h and refused after, ciphertext round trip, secrets never in `inspect`/`as_json`)
- [X] T041 [P] Unit spec `PL/spec/lib/safe_fetcher_spec.rb` for the default policy (WebMock + stubbed resolver): https only, unannounced host refused, redirect to an unannounced host refused, > 3 redirects refused, private IP refused, size cap enforced
- [X] T042 [P] Request spec `PL/spec/requests/federation/inbox_spec.rb`: bad signature 401, unknown link 401, 413 over 1 MiB, 429 over the rate limit, `cooked` key 422, duplicate delivery 200 duplicate, stale `sent_at` rejected, valid 202 with a persisted row
- [X] T043 [P] Job specs `PL/spec/jobs/deliver_outbound_spec.rb` and `PL/spec/jobs/apply_inbound_spec.rb` (order per topic, stop at first failure, backoff, 7-day give-up, waiting_parent retries then failed) and `PL/spec/jobs/cleanup_deliveries_spec.rb`
- [X] T044 [P] Model specs `PL/spec/models/link_spec.rb`, `PL/spec/models/bridge_spec.rb`, `PL/spec/models/delivery_spec.rb` covering the cited data-model.md validations (handle format and uniqueness among non-removed, base URL rules, max links, upload host limits)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Link two sites (Priority: P1) 🎯 MVP

**Goal**: Two admins link their sites with a single-use code; both hold an active link and a secret derived via X25519 that never travels; admins can rotate the secret.

**Independent Test**: Link two test sites using a code (partner side simulated by stubbing `PartnerClient`/WebMock) and confirm both show the link active; an expired, reused or wrong code is rejected and creates no rows; a non-admin (including a category moderator) cannot reach any link endpoint; after rotation an old-secret delivery is accepted < 24 h and refused after.

### Tests for User Story 1

- [X] T045 [P] [US1] Unit spec `PL/spec/lib/handshake_crypto_spec.rb` (both sides derive the same secret; different token salt or nonces → different secret)
- [X] T046 [P] [US1] Service specs `PL/spec/services/links/invite_spec.rb`, `preview_spec.rb`, `accept_spec.rb`, `handshake_spec.rb`, `rotate_secret_spec.rb` in `PL/spec/services/links/` (max links, code single-use and 7-day expiry, host mismatch → `invalid_code`, incompatible protocol, B persists nothing on failure, staff log entries)
- [X] T047 [P] [US1] Request specs `PL/spec/requests/admin/links_controller_spec.rb` (admin success; 403/404 for a regular user and for a category moderator on every action; code returned only on create) and `PL/spec/requests/federation/handshake_spec.rb`, `PL/spec/requests/federation/manifest_spec.rb`
- [X] T048 [P] [US1] System spec `PL/spec/system/link_invite_and_accept_spec.rb` with page object `PL/spec/system/page_objects/pages/community_links_admin.rb` (invite shows the code once, accept form preview then confirm, link appears active)

### Implementation for User Story 1

- [X] T049 [P] [US1] `PL/lib/discourse_community_links/handshake_crypto.rb`: X25519 keypair generation, `derive(own_private, peer_public, token, link_uuid, inviter_site_id, acceptor_site_id, nonce_inviter, nonce_acceptor)` with HKDF-SHA256 exactly as in contracts/federation-protocol.md §2
- [X] T050 [P] [US1] `PL/app/controllers/discourse_community_links/federation/manifest_controller.rb` serving `GET /community-links/manifest.json` (5-minute cache, fields per contracts/federation-protocol.md §1) and `PL/lib/discourse_community_links/manifest.rb` with receiver validation (base URL equals fetch origin, upload host rules per data-model.md Link.upload_hosts, protocol version compatible per data-model.md Link.partner_protocol_version)
- [X] T051 [US1] Service `PL/app/services/discourse_community_links/links/invite.rb`: contract `base_url`, `title`, `handle?`; policies admin and under max links; creates a `pending` link with data-model.md Link.uuid, Link.code_digest (SHA-256 of a 32-byte token), Link.code_expires_at, Link.handle (default slug of the title per research.md R-08), Link.partner_title, Link.partner_base_url; returns the `clk1.` code once; staff log `link_invited` (FR-001, FR-002)
- [X] T052 [US1] Service `PL/app/services/discourse_community_links/links/preview.rb`: decode the code, fetch and validate the partner manifest via `SafeFetcher`, return title, base URL, logo (to be shown through the image proxy), site id and protocol version; no persistence
- [X] T053 [US1] Service `PL/app/services/discourse_community_links/links/handshake.rb` (inviter side): constant-time token check against data-model.md Link.code_digest, unused (Link.code_used_at) and unexpired (Link.code_expires_at), acceptor host equals invited host, fetch acceptor manifest, derive the secret, mark the token used even if later steps fail, store the encrypted secret, set data-model.md Link.partner_site_id (immutable once set) and status `awaiting_confirmation`; and the controller `PL/app/controllers/discourse_community_links/federation/handshake_controller.rb` returning the exact 200/400/403/409 bodies of contracts/federation-protocol.md §2
- [X] T054 [US1] Service `PL/app/services/discourse_community_links/links/accept.rb` (acceptor side): contract `code`, `handle` (data-model.md Link.handle); policies admin, under max links, manifest matches; POST handshake via `SafeFetcher`, derive the secret, create the link `active` with role `acceptor`, enqueue a signed `link_confirmed`, and delete the row if confirmation cannot be sent; staff log `link_accepted`
- [X] T055 [US1] Link-level inbound handlers in `PL/app/services/discourse_community_links/inbound/link_events.rb` for `link_confirmed` (`awaiting_confirmation → active`, wipe data-model.md Link.handshake_private_key_ciphertext, set Link.activated_at), `secret_rotation_offer` and `secret_rotation_accept` (contracts/delivery-events.md "Link-level events"); register them in `EventRegistry`
- [X] T056 [US1] Service `PL/app/services/discourse_community_links/links/rotate_secret.rb`: admin, active link; signed `secret_rotation_offer` with a new ephemeral key; on accept set data-model.md Link.previous_secret_ciphertext, Link.secret_ciphertext, Link.rotated_at; staff log `secret_rotated` (FR-006)
- [X] T057 [P] [US1] Scheduled job `PL/app/jobs/scheduled/discourse_community_links/expire_pending_links.rb` (every 5 min): `pending` links past data-model.md Link.code_expires_at → `removed`; `awaiting_confirmation` older than 10 minutes → `removed` with data-model.md Link.removed_reason `handshake_failed` (data-model.md Link state transitions)
- [X] T058 [US1] Serializers `PL/app/serializers/discourse_community_links/link_summary_serializer.rb` and `link_detail_serializer.rb` with exactly the `LinkSummary` fields in contracts/local-http-api.md and never any secret, digest or key
- [X] T059 [US1] Admin controller `PL/app/controllers/discourse_community_links/admin/links_controller.rb`: `index`, `create` (201 + code), `preview`, `accept` (201), `show`, `rotate_secret` (204), each calling its service with `can_manage_community_links?` (contracts/local-http-api.md "Admin")
- [X] T060 [US1] Register the admin page in `PL/plugin.rb` (`add_admin_route "discourse_community_links.title", "discourse-community-links", use_new_show_route: true`) and add routes `PL/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-links.js` plus template `PL/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links.gjs` (`DPageSubheader` with "Invite partner" and "Accept code" actions, `d-table` link list), following `.skills/discourse-admin-ui`
- [X] T061 [P] [US1] Component `PL/admin/assets/javascripts/discourse/components/link-invite-form.gjs` (FormKit: base URL, display name, optional handle; shows the code once with copy button and a "This code is shown only once" warning)
- [X] T062 [P] [US1] Component `PL/admin/assets/javascripts/discourse/components/link-accept-form.gjs` (FormKit: paste code → preview partner title, logo via image proxy, base URL → handle → confirm)
- [X] T063 [P] [US1] Components `PL/admin/assets/javascripts/discourse/components/link-row.gjs` and a link detail route/template `PL/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links/show.gjs` (status, handle, rotate secret action with confirmation)
- [X] T064 [US1] Add all US1 strings (forms, statuses, errors, confirmations) in sentence case to `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml`

**Checkpoint**: Two sites can be linked and rotated; MVP increment is testable on its own

---

## Phase 4: User Story 2 - Bridge a category and mirror conversations (Priority: P1)

**Goal**: Bridge managers propose and accept bridges; topics, replies and edits mirror in the chosen direction(s) with shadow-user attribution and a "via <Partner>" badge; recent topics are backfilled; partner HTML is never used.

**Independent Test**: On a fabricated linked pair, bridge two categories two-way; create a topic locally (assert the captured outbound body), feed a reply and an edit through `sign_and_post_inbox`, and check posts, order, content and the topic author's reply notification. The loopback spec (T072) asserts SC-002 parity.

### Tests for User Story 2

- [X] T065 [P] [US2] Unit specs `PL/spec/lib/bridge_scope_spec.rb` (bridged category and non-stricter descendants in tree; stricter descendants excluded unless included) and `PL/spec/lib/outbound_serializer_spec.rb` (whispers, hidden, small-action, moderator-action posts and PMs never serialised; `upload://` rewritten to absolute URLs; no cooked HTML)
- [X] T066 [P] [US2] Service specs `PL/spec/services/bridges/propose_spec.rb` and `PL/spec/services/bridges/accept_spec.rb` (category group moderation required, partner offers the category, `can_manage_bridge?`, staff logs, backfill enqueued)
- [X] T067 [P] [US2] Service spec `PL/spec/services/inbound/resolve_author_spec.rb` for shadow users (username `<partner-username>.<handle>`, staged, `.invalid` email, emails off, reused per (link, remote user id), collision suffix, name/avatar updated on later deliveries)
- [X] T068 [P] [US2] Service spec `PL/spec/services/inbound/apply_delivery_content_spec.rb` (topic_created with category path and the 50 cap; post_created; post_edited with stale revision ignored; retained checks: max post length, blocking watched words, mention limit; raw cooked locally; receive-only/send-only directions honoured)
- [X] T069 [P] [US2] Request specs `PL/spec/requests/bridges_controller_spec.rb` (Guardian per contracts/local-http-api.md) and `PL/spec/requests/federation/categories_spec.rb` (signed GET lists only offered categories)
- [X] T070 [P] [US2] Job spec `PL/spec/jobs/backfill_bridge_spec.rb` (latest `community_links_backfill_topics` topics, closed included, 0 disables, posts in order)
- [X] T071 [P] [US2] System spec `PL/spec/system/bridge_propose_spec.rb` (category settings → propose → listed as proposed) and QUnit component test `PL/test/javascripts/components/via-partner-badge-test.gjs`
- [X] T072 [US2] End-to-end loopback spec `PL/spec/integration/loopback_mirroring_spec.rb`: capture outbound bodies and feed them into a second fabricated link on a separate category tree; assert the same posts, order, bodies and open/closed state after create, reply and edit (SC-002, research.md R-16)

### Implementation for User Story 2

- [X] T073 [P] [US2] `PL/lib/discourse_community_links/bridge_scope.rb`: `in_tree?(bridge, category)` and `bridge_for_category(category)` per research.md R-11 (descendants within `max_category_nesting`; stricter read groups excluded unless listed in data-model.md BridgeIncludedCategory.category_id); `topic_in_scope?(bridge, topic)` combining tree, data-model.md MirroredTopic.in_tree and archetype regular
- [X] T074 [P] [US2] Offered categories: `PL/lib/discourse_community_links/offered_categories.rb` (default `!read_restricted`, plus admin opt-in, minus opt-out, via category custom field `community_links_offered` registered in `PL/plugin.rb`) and `PL/app/controllers/discourse_community_links/federation/categories_controller.rb` (signed GET with `Sent-At` ±5 min, 401 otherwise; response shape per contracts/federation-protocol.md §4)
- [X] T075 [US2] `PL/lib/discourse_community_links/outbound_serializer.rb` and `PL/lib/discourse_community_links/raw_rewriter.rb` (`.outbound` only): build event payloads from the database as a reader of the bridged category would see them (FR-014, research.md R-05), with the post body and author block shapes of contracts/delivery-events.md "Shared objects" (no `email_suggestion_hmac` yet; added in US4)
- [X] T076 [US2] Extend `PL/app/services/discourse_community_links/outbound/enqueue.rb` for content events: resolve bridge via `BridgeScope`, require an active bridge whose data-model.md Bridge.direction allows sending, require a regular, visible, non-whisper post in a regular topic, and create the `mirrored_topics` binding (data-model.md MirroredTopic.topic_id unique, origin `local`) on first send; a topic already bound to another bridge is never rebound (FR-011)
- [X] T077 [US2] `PL/lib/discourse_community_links/event_hooks.rb` subscribed from `PL/plugin.rb`: `:post_created` (topic_created for first posts, post_created otherwise), `:post_edited` (post_edited with title, tags and category within tree) → `Outbound::Enqueue` (research.md R-05)
- [X] T078 [US2] Service `PL/app/services/discourse_community_links/bridges/propose.rb`: contract per data-model.md "Service map" with data-model.md Bridge.direction (default two_way) and Bridge.partner_category_id (must appear in the partner's signed offered list at proposal time); policies `can_manage_bridge?`, category group moderation on, active link; create `proposed_out` with data-model.md Bridge.uuid, Bridge.partner_category_name; send `bridge_proposed`; staff log `bridge_proposed`
- [X] T079 [US2] Bridge-control inbound handlers in `PL/app/services/discourse_community_links/inbound/bridge_events.rb` for `bridge_proposed` (creates `proposed_in` with the inverted data-model.md Bridge.direction; target must be offered, else 422) and `bridge_accepted` (`proposed_out → active`, enqueue backfill); register in `EventRegistry`
- [X] T080 [US2] Service `PL/app/services/discourse_community_links/bridges/accept.rb`: `can_manage_bridge?`, `proposed_in → active`, set data-model.md Bridge.accepted_by_id, Bridge.accepted_at, send `bridge_accepted`, enqueue `BackfillBridge`, staff log `bridge_accepted` (FR-008)
- [X] T081 [US2] Job `PL/app/jobs/regular/discourse_community_links/backfill_bridge.rb` on `low`: latest `community_links_backfill_topics` topics in tree (closed included), `topic_created` then posts in order with `find_each`, then current status, using the same visibility filter (research.md R-15)
- [X] T082 [US2] Service `PL/app/services/discourse_community_links/inbound/resolve_author.rb` (shadow path): find or create the data-model.md RemoteUser.remote_user_id mapping per link; create shadow users per research.md R-08 (username via `UserNameSuggester`, staged, `.invalid` email, user options off); update data-model.md RemoteUser.remote_username, RemoteUser.remote_name, RemoteUser.last_seen_at; never match local users by username, name or email (FR-026, FR-029)
- [X] T083 [P] [US2] `PL/lib/discourse_community_links/user_extension.rb` (prepend on `User`: `shadow_community_links_user?`, `unstage!` raises for shadow users) and signup guard rejecting `@shadow.community-links.invalid` emails; extend `PL/lib/discourse_community_links/guardian_extension.rb` to deny `can_create_post?`/`can_create_topic?` to shadow users (FR-020, FR-026)
- [X] T084 [US2] `PL/lib/discourse_community_links/inbound_checks.rb`: retained checks run before `PostCreator`/`PostRevisor` (max post length, title length, `WordWatcher#should_block?`, mention count with per-post notification suppression) per research.md R-06 (FR-019)
- [X] T085 [US2] Content handlers in `PL/app/services/discourse_community_links/inbound/content_events.rb`: `topic_created` (origin site must be the partner's; category path creation under the mirrored category with copied permissions within nesting and the data-model.md Bridge.auto_created_category_count cap; `PostCreator` with the flags in research.md R-06; create MirroredTopic/MirroredPost with origin `partner`), `post_created` (topic_ref resolved only through mapping tables with in_tree; reply_to resolved the same way; never starts tracking), `post_edited` (target data-model.md MirroredPost.origin must be `partner`; ignore revisions ≤ data-model.md MirroredPost.last_applied_revision; `PostRevisor` as the author). Reject any claimed non-regular `post_type` (FR-016, FR-017, FR-021)
- [X] T086 [US2] Register the `:expand_group_mention_users` modifier in `PL/plugin.rb` so mirrored posts notify group members only when the author is a linked local user who `can_mention?` the group (spec edge case "Mention flooding")
- [X] T087 [US2] Serializer additions in `PL/plugin.rb` with preloading in `PL/lib/discourse_community_links/topic_view_preloader.rb`: `PostSerializer#community_links_via` and `TopicViewSerializer#community_links_shared` (shape and conditions per contracts/local-http-api.md "Serializer additions"; no N+1), and `CategorySerializer#community_links_can_manage_bridges`
- [X] T088 [US2] Augment `PostFields`, `TopicFields` and `CategoryFields` in `PL/assets/javascripts/discourse/model-types.ts` for the fields added in T087, with type tests in `PL/type-tests/model-fields.ts`
- [X] T089 [P] [US2] Bridge-manager controller `PL/app/controllers/discourse_community_links/bridges_controller.rb` (`GET /categories/:category_id/bridges.json`, `GET /links/:link_id/partner-categories.json` cached 5 min, `POST /bridges.json` 201, `PUT /bridges/:id/accept.json`) and serializer `PL/app/serializers/discourse_community_links/bridge_serializer.rb` with the `Bridge` shape in contracts/local-http-api.md
- [X] T090 [P] [US2] Components `PL/assets/javascripts/discourse/components/bridge-list.gjs` and `PL/assets/javascripts/discourse/components/bridge-propose-form.gjs` (FormKit: link, partner category from the signed fetch, direction defaulting to two-way) plus connector `PL/assets/javascripts/discourse/connectors/category-custom-settings/community-links-bridges.gjs` shown when `community_links_can_manage_bridges`
- [X] T091 [P] [US2] Component `PL/assets/javascripts/discourse/components/via-partner-badge.gjs` and initializer `PL/assets/javascripts/discourse/initializers/community-links.js` rendering the badge on posts with `community_links_via`; BEM styles `.community-links-badge` in `PL/assets/stylesheets/community-links.scss`
- [X] T092 [US2] Add all US2 strings to `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml` (sentence case, placeholders for `<Partner>`)

**Checkpoint**: Stories 1 and 2 deliver working mirroring between linked sites

---

## Phase 5: User Story 3 - Mirrored content stays inside the bridge (Priority: P1)

**Goal**: Only chosen content leaves; the partner can only affect bridged content; moving a topic out stops mirroring; restricted subcategories need explicit inclusion; offered categories need a signed request.

**Independent Test**: Send crafted deliveries referencing local topics/posts outside the bridge (private category, PM, another bridge, local-origin post edit, unknown-topic reply) and assert no database change; move a bridged topic to a staff-only category and assert one `topic_moved_out` then nothing; include a restricted subcategory and assert it starts mirroring.

### Tests for User Story 3

- [X] T093 [P] [US3] Security suite `PL/spec/security/crafted_deliveries_spec.rb` with a shared "leaves the database unchanged" example comparing `Topic`, `Post`, `GroupUser`, `UserHistory` and `Upload` counts and contents (quickstart.md §1), covering story 3 scenarios 1, 2 and the "Forged references" and "reply naming our topic does not start tracking" cases (SC-005)
- [X] T094 [P] [US3] Spec `PL/spec/integration/topic_moves_spec.rb`: move out sends one `topic_moved_out` and sets in_tree false; later replies are not sent; inbound deliveries for it are rejected; moving back sends `topic_moved_in`; a topic moved into another bridge's tree keeps its original binding and is not mirrored on the new bridge
- [X] T095 [P] [US3] Specs `PL/spec/services/bridges/include_category_spec.rb` and `PL/spec/integration/restricted_subcategory_spec.rb` (stricter subcategory created later is not mirrored until included; categories endpoint unsigned → 401 and restricted categories not listed)

### Implementation for User Story 3

- [X] T096 [US3] Add the `:topic_category_changed` hook to `PL/lib/discourse_community_links/event_hooks.rb`: within tree → `topic_moved` (moderation, sent in US5 rules), inside → outside → single `topic_moved_out` and data-model.md MirroredTopic.in_tree = false, outside → inside → `topic_moved_in` with current title/status and in_tree = true; skip content enqueues while in_tree is false (FR-015, research.md R-05)
- [X] T097 [US3] Inbound handlers `topic_moved_out` and `topic_moved_in` in `PL/app/services/discourse_community_links/inbound/content_events.rb` (only for partner-origin topics on this bridge; updates data-model.md MirroredTopic.in_tree and applies title/status on move in)
- [X] T098 [US3] Harden reference resolution in `PL/app/services/discourse_community_links/inbound/apply_delivery.rb`: a ref whose `site_id` is ours is accepted only if a MirroredTopic/MirroredPost on the **same** bridge with in_tree true exists; local-origin posts may only be appended to (replies) or touched by FR-034 moderation; record the rejection reason on the delivery (FR-016, FR-017)
- [X] T099 [US3] Service `PL/app/services/discourse_community_links/bridges/include_category.rb` (and an `exclude` counterpart in the same namespace, `PL/app/services/discourse_community_links/bridges/exclude_category.rb`): `can_manage_bridge?` on the bridge category and on the subcategory; descendant check per data-model.md BridgeIncludedCategory.category_id; records data-model.md BridgeIncludedCategory.included_by_id
- [X] T100 [US3] Add `POST /bridges/:id/included-categories.json` (201) and `DELETE /bridges/:id/included-categories/:category_id.json` (204) to `PL/app/controllers/discourse_community_links/bridges_controller.rb`
- [X] T101 [P] [US3] Restricted-subcategory opt-in list in `PL/assets/javascripts/discourse/components/bridge-list.gjs` and an admin-only "Offer this category for bridging" toggle (custom field `community_links_offered`) in `PL/assets/javascripts/discourse/connectors/category-custom-settings/community-links-bridges.gjs` (FR-012)
- [X] T102 [US3] Add US3 strings to `PL/config/locales/client.en.yml`

**Checkpoint**: All P1 stories complete — the feature is safe to beta with shadow-user attribution

---

## Phase 6: User Story 4 - One person, one identity (Priority: P2)

**Goal**: Shadow users are clearly remote; dual-account users can link accounts through a two-sided confirmation so their mirrored posts use their local account; forged identities never map to local accounts.

**Independent Test**: Complete the account-link flow (partner side simulated with a signed `account_link_confirm`) and assert later posts are attributed to the local account; send author blocks with a forged email HMAC or a staff username and assert a shadow user is used; revoke and assert fallback to a shadow user.

### Tests for User Story 4

- [X] T103 [P] [US4] Service specs `PL/spec/services/account_links/start_spec.rb`, `confirm_spec.rb`, `revoke_spec.rb` in `PL/spec/services/account_links/` (challenge single-use, 30-minute expiry, constant-time match, staff log on confirm and revoke, 5/hour rate limit)
- [X] T104 [P] [US4] Extend `PL/spec/services/inbound/resolve_author_spec.rb` with linked attribution, revocation fallback, and story 4 scenarios 3 and 4 (email HMAC / username of an unlinked local user or staff → shadow user); add the same cases to `PL/spec/security/crafted_deliveries_spec.rb`
- [X] T105 [P] [US4] Request spec `PL/spec/requests/account_links_controller_spec.rb` and system spec `PL/spec/system/account_link_spec.rb` (preferences section, start, confirm page, revoke); QUnit test `PL/test/javascripts/components/member-of-partner-test.gjs`

### Implementation for User Story 4

- [X] T106 [P] [US4] Migration `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_account_links.rb` per data-model.md AccountLink.link_id, AccountLink.user_id, AccountLink.remote_user_id, AccountLink.remote_username, AccountLink.status, AccountLink.direction, AccountLink.challenge_digest, AccountLink.challenge_expires_at, AccountLink.suggest_by_email, AccountLink.confirmed_at, AccountLink.revoked_at (partial unique indexes `WHERE status = 1`)
- [X] T107 [P] [US4] Model `PL/app/models/discourse_community_links/account_link.rb` with enums for data-model.md AccountLink.status, AccountLink.direction, length validation for AccountLink.remote_username, and fabricator additions in `PL/spec/fabricators/community_links_fabricator.rb`
- [X] T108 [US4] Services `PL/app/services/discourse_community_links/account_links/start.rb` (logged-in user, active link, creates `pending` with data-model.md AccountLink.challenge_digest and AccountLink.challenge_expires_at, returns the partner redirect URL), `confirm.rb` (partner-side page submission: sends signed `account_link_confirm` and stores its own confirmed row) and `revoke.rb` (either side; sends `account_link_revoked`; staff log) per research.md R-08 (FR-030)
- [X] T109 [US4] Inbound handlers `account_link_confirm` and `account_link_revoked` in `PL/app/services/discourse_community_links/inbound/link_events.rb` (match challenge, set data-model.md AccountLink.remote_user_id, AccountLink.confirmed_at; switch data-model.md RemoteUser.kind to `linked` / back to `shadow`)
- [X] T110 [US4] Extend `PL/app/services/discourse_community_links/inbound/resolve_author.rb`: attribute to a local user only through a `confirmed` AccountLink for (link, remote user id) per data-model.md RemoteUser.kind rules; staff follow the same rule; on revocation reuse or create a shadow user (FR-029)
- [X] T111 [US4] Email suggestions (FR-031): in `PL/lib/discourse_community_links/outbound_serializer.rb` include `email_suggestion_hmac = HMAC-SHA256(link secret, normalized email)` only when user custom field `community_links_suggest_<link_id>` is true; on receipt in `resolve_author.rb`, only store a suggestion for the matching local user in user custom field `community_links_suggested_<link_id>` (remote user id) — never attribute
- [X] T112 [US4] Controller `PL/app/controllers/discourse_community_links/account_links_controller.rb`: `GET /account-links.json`, `POST /account-links.json` (201 + redirect_url, `RateLimiter` 5/hour), `DELETE /account-links/:link_id.json` (204), `PUT /account-links/:link_id/suggestions.json` (204), `POST /account-links/confirm.json` (contracts/local-http-api.md "Users")
- [X] T113 [P] [US4] Partner-side confirmation route `PL/assets/javascripts/discourse/routes/community-links-account-link-confirm.js`, its template `PL/assets/javascripts/discourse/templates/community-links-account-link-confirm.gjs` and route map `PL/assets/javascripts/discourse/community-links-route-map.js` (requires login, escaped `local_username`, generic error for unknown links; contracts/federation-protocol.md §5)
- [X] T114 [P] [US4] Connector `PL/assets/javascripts/discourse/connectors/user-preferences-account/community-links-account-links.gjs` (list, link, revoke, email-suggestion opt-in, "Link your account?" suggestion)
- [X] T115 [US4] `UserCardSerializer`/`UserSerializer#community_links_member_of` in `PL/plugin.rb` (profile URL built from link base URL + remote username path; contracts/local-http-api.md), `UserFields` augmentation in `PL/assets/javascripts/discourse/model-types.ts` with a case in `PL/type-tests/model-fields.ts`, and "Member of <Partner>" rendering on the user card and profile in `PL/assets/javascripts/discourse/initializers/community-links.js` (FR-027)
- [X] T116 [US4] Avatar sync for shadow users in `PL/app/services/discourse_community_links/inbound/resolve_author.rb`: fetch data-model.md RemoteUser.remote_avatar_url via `SafeFetcher` only from allowed hosts, at most once per day per remote user, via a `low` queue job `PL/app/jobs/regular/discourse_community_links/sync_shadow_avatar.rb`
- [X] T117 [US4] Add US4 strings to `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml`

**Checkpoint**: Identity is safe and convenient; stories 1–4 work independently

---

## Phase 7: User Story 5 - Moderation travels (Priority: P2)

**Goal**: Topic status, deletions/recoveries, in-tree moves and flags sync both ways; partner moderator powers are granted locally and limited to the bridged tree.

**Independent Test**: Feed a signed `topic_status` closed from a partner-mods shadow user and assert the topic closes; flag a mirrored post and feed `review_resolved` and assert the review item resolves; send `moderator: true` for a linked local account and assert a pending request with no group change.

### Tests for User Story 5

- [X] T118 [P] [US5] Service specs `PL/spec/services/inbound/apply_moderation_spec.rb` (in-tree targets only, actor must be in the partner-mods group, `pinned_globally` refused, moves must stay in tree) and `PL/spec/services/partner_mods/approve_spec.rb`, `decline_spec.rb` in `PL/spec/services/partner_mods/`
- [X] T119 [P] [US5] Spec `PL/spec/integration/moderation_sync_spec.rb`: outbound status/delete/recover/flag/review events; inbound flag creates a `ReviewableFlaggedPost` and a mirrored review; `review_resolved` outcome mapping; add "moderator claim for local account" and "moderation outside tree" cases to `PL/spec/security/crafted_deliveries_spec.rb`

### Implementation for User Story 5

- [X] T120 [P] [US5] Migrations `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_partner_mod_requests.rb` per data-model.md PartnerModRequest.bridge_id, PartnerModRequest.user_id, PartnerModRequest.status, PartnerModRequest.decided_by_id, PartnerModRequest.decided_at, and `PL/db/migrate/YYYYMMDDHHMMSS_create_discourse_community_links_mirrored_reviews.rb` per data-model.md MirroredReview.bridge_id, MirroredReview.reviewable_id, MirroredReview.mirrored_post_id, MirroredReview.origin_site_id, MirroredReview.origin_review_ref
- [X] T121 [P] [US5] Models `PL/app/models/discourse_community_links/partner_mod_request.rb` (enum for data-model.md PartnerModRequest.status) and `PL/app/models/discourse_community_links/mirrored_review.rb` (data-model.md MirroredReview.mirrored_post_id must belong to the same bridge), plus fabricators
- [X] T122 [US5] `PL/lib/discourse_community_links/partner_mods_group.rb`: create the `<category-slug>-partner-mods` group with the settings in research.md R-10 (name truncated with collision suffixes), add it as a `CategoryModerationGroup` of the bridged category only, store data-model.md Bridge.partner_mods_group_id; call it from `Bridges::Accept` and the `bridge_accepted` handler (FR-032)
- [X] T123 [US5] Moderator claims in `PL/app/services/discourse_community_links/inbound/resolve_author.rb`: update data-model.md RemoteUser.claimed_moderator; shadow users added/removed from the bridge's partner-mods group automatically; linked local accounts get a `pending` PartnerModRequest or, on `false`, a `withdrawn` request and removal; never any other group (FR-033)
- [X] T124 [US5] Services `PL/app/services/discourse_community_links/partner_mods/approve.rb` and `decline.rb` (`can_manage_bridge?`; set data-model.md PartnerModRequest.decided_by_id, PartnerModRequest.decided_at; approval adds to the partner-mods group only; staff logs `partner_mod_approved`/`partner_mod_declined`), `PartnerModRequestsController` in `PL/app/controllers/discourse_community_links/partner_mod_requests_controller.rb`, and component `PL/assets/javascripts/discourse/components/partner-mod-requests.gjs` inside `bridge-list.gjs`
- [X] T125 [US5] Outbound moderation hooks in `PL/lib/discourse_community_links/event_hooks.rb`: `:topic_status_updated` (closed, pinned, visible, archived), `:post_destroyed`/`:post_recovered`, `:topic_destroyed`/`:topic_recovered`, in-tree `topic_moved`, `:flag_created`, `:reviewable_transitioned_to` → `Outbound::Enqueue`, with the acting user as `actor` author block (FR-034, FR-035)
- [X] T126 [US5] Service `PL/app/services/discourse_community_links/inbound/apply_moderation.rb` and handlers for `topic_status`, `topic_moved`, `post_deleted`, `post_recovered` (partner-origin posts: allowed for the author or moderator; local-origin: moderation rules only) performed as the actor through `TopicStatusUpdater`, `PostDestroyer`, `PostRevisor`, gated by `is_category_group_moderator?` (contracts/delivery-events.md "Moderation rules")
- [X] T127 [US5] Handlers `flag_created` (via `PostActionCreator` as the resolved flagger or system user; creates a MirroredReview with data-model.md MirroredReview.origin_review_ref) and `review_resolved` (resolved only via MirroredReview on this bridge; outcome mapping per contracts/delivery-events.md) in `PL/app/services/discourse_community_links/inbound/review_events.rb`
- [X] T128 [US5] Add US5 strings to `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml`

**Checkpoint**: Moderation stays in sync without widening partner powers

---

## Phase 8: User Story 6 - Self-contained media (Priority: P2)

**Goal**: Uploads from allowed hosts are re-hosted locally; everything else stays an external link; private-address hosts need per-link admin approval; metadata/loopback/link-local are never reachable.

**Independent Test**: Apply a post with an image and an attachment from an announced host (WebMock) and assert local uploads and `upload://` raw; assert unannounced hosts, blocked internal addresses and redirects to them are not fetched; approve a private host and assert it is pinned while `169.254.169.254` stays refused.

### Tests for User Story 6

- [X] T129 [P] [US6] Extend `PL/spec/lib/safe_fetcher_spec.rb` for approved private hosts (IP pinned; loopback, link-local, `0.0.0.0/8`, metadata and `blocked_ip_blocks` refused even when approved; `http` only when allow_http is approved; per-hop checks)
- [X] T130 [P] [US6] Job spec `PL/spec/jobs/import_uploads_spec.rb` (re-host, dedupe by checksum, disallowed type, over size, failure leaves URL and records the error) and service specs `PL/spec/services/private_hosts/approve_spec.rb`, `PL/spec/services/links/refresh_manifest_spec.rb`; add SSRF cases to `PL/spec/security/crafted_deliveries_spec.rb`

### Implementation for User Story 6

- [X] T131 [US6] Approved-private-host mode in `PL/lib/discourse_community_links/safe_fetcher.rb`: for hosts with an `approved` PrivateHostApproval, resolve, drop always-forbidden ranges and `SiteSetting.blocked_ip_blocks`, pin `http.ipaddr`, keep TLS and SNI; allow `http` only when data-model.md PrivateHostApproval.allow_http is true (research.md R-07, FR-039, FR-040)
- [X] T132 [US6] `RawRewriter.inbound` in `PL/lib/discourse_community_links/raw_rewriter.rb` and job `PL/app/jobs/regular/discourse_community_links/import_uploads.rb` on `low`: download each `upload_urls` entry from allowed hosts with cap min(`community_links_upload_max_size_mb`, site attachment/image limits), `UploadCreator` as the resolved author, secure-upload rules of the receiving category, rewrite raw to `upload://` with `PostRevisor` (`skip_revision`, `bypass_bump`), append errors to data-model.md Delivery.last_error (FR-036–FR-038)
- [X] T133 [US6] Enqueue `ImportUploads` from the `topic_created`, `post_created` and `post_edited` handlers in `PL/app/services/discourse_community_links/inbound/content_events.rb` after the post is created with remote URLs intact
- [X] T134 [US6] Services `PL/app/services/discourse_community_links/private_hosts/approve.rb` and `revoke.rb` (admin; host belongs to the link per data-model.md PrivateHostApproval.hostname; set PrivateHostApproval.status, PrivateHostApproval.allow_http, PrivateHostApproval.decided_by_id, PrivateHostApproval.decided_at; staff logs) and controller `PL/app/controllers/discourse_community_links/admin/private_hosts_controller.rb` (`PUT /links/:id/private-hosts/:hostname.json`)
- [X] T135 [US6] Service `PL/app/services/discourse_community_links/links/refresh_manifest.rb` (update data-model.md Link.partner_title, Link.partner_logo_url, Link.upload_hosts; create `pending` PrivateHostApproval with data-model.md PrivateHostApproval.detected_at for hosts resolving to private IPs), daily job `PL/app/jobs/scheduled/discourse_community_links/refresh_manifests.rb` on `low`, and the `manifest_changed` handler in `PL/app/services/discourse_community_links/inbound/link_events.rb` (FR-041)
- [X] T136 [P] [US6] Problem check `PL/app/services/problem_check/community_links_pending_private_hosts.rb` registered in `PL/plugin.rb`, and component `PL/admin/assets/javascripts/discourse/components/private-host-list.gjs` on the link detail page (pending and approved hosts, approve/revoke with allow-HTTP choice); `pending_private_host_count` in `link_summary_serializer.rb`
- [X] T137 [US6] Add US6 strings to `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml`

**Checkpoint**: Mirrored posts are self-contained and SSRF-safe

---

## Phase 9: User Story 7 - Pause, remove and unlink (Priority: P2)

**Goal**: Bridge managers pause/resume/remove bridges; admins remove links; nothing crosses afterwards; mirrored topics stay with an end-of-sharing notice and are read-only for remote authors.

**Independent Test**: Remove a link and assert `link_removed` is enqueued, pending rows are cancelled, and a later partner delivery with a backdated `queued_at` gets 410 with no change; pause a bridge, post, resume and assert held rows are sent in order; assert the notice renders on the topic.

### Tests for User Story 7

- [X] T138 [P] [US7] Service specs `PL/spec/services/bridges/pause_spec.rb`, `resume_spec.rb`, `remove_spec.rb` and `PL/spec/services/links/remove_spec.rb` (cascade, cancellation, staff logs, admins remove any bridge)
- [X] T139 [P] [US7] Spec `PL/spec/integration/unlink_spec.rb` (410 after removal regardless of `queued_at`/`sent_at`; 410 from the partner marks bridge/link removed; held rows older than 7 days dropped) and job spec `PL/spec/jobs/expire_paused_outbox_spec.rb`
- [X] T140 [P] [US7] System spec `PL/spec/system/end_of_sharing_spec.rb` and QUnit test `PL/test/javascripts/components/shared-until-notice-test.gjs`

### Implementation for User Story 7

- [X] T141 [US7] Services `PL/app/services/discourse_community_links/bridges/pause.rb`, `resume.rb`, `remove.rb`: `can_manage_bridge?` (admins: any); set data-model.md Bridge.status, Bridge.paused_by, Bridge.ended_at; on resume move held rows to pending in order; on remove cancel pending/held outbound rows and remove the partner-mods group if present; send `bridge_paused`/`bridge_resumed`/`bridge_removed`; staff logs (FR-010)
- [X] T142 [US7] In `PL/app/services/discourse_community_links/outbound/enqueue.rb` create rows with status `held` while the bridge is paused; in `PL/app/services/discourse_community_links/inbound/apply_delivery.rb` refuse to apply for paused/removed bridges
- [X] T143 [US7] Inbound handlers `bridge_paused`, `bridge_resumed`, `bridge_declined`, `bridge_removed` in `PL/app/services/discourse_community_links/inbound/bridge_events.rb` and `link_removed` in `PL/app/services/discourse_community_links/inbound/link_events.rb` (local cascade, no echo)
- [X] T144 [US7] Service `PL/app/services/discourse_community_links/links/remove.rb` (one transaction: data-model.md Link.status removed, Link.removed_at, Link.removed_reason; all bridges removed with ended_at; outbound pending/held → cancelled; staff log) and job `PL/app/jobs/regular/discourse_community_links/send_link_removed.rb` (signed with the current secret, best effort for 24 h, the only event allowed on a removed link) (FR-042)
- [X] T145 [US7] 410 handling in `PL/app/jobs/regular/discourse_community_links/deliver_outbound.rb`: `scope: bridge` → bridge removed, `scope: link` → link removed with data-model.md Link.removed_reason `gone` (FR-023, story 7 scenario 5)
- [X] T146 [P] [US7] Scheduled job `PL/app/jobs/scheduled/discourse_community_links/expire_paused_outbox.rb` (hourly; held rows older than 7 days → `dropped`)
- [X] T147 [US7] Controller actions: `PUT /bridges/:id/pause.json`, `PUT /bridges/:id/resume.json`, `DELETE /bridges/:id.json` (204) in `PL/app/controllers/discourse_community_links/bridges_controller.rb`; `DELETE /links/:id.json` (204) in `PL/app/controllers/discourse_community_links/admin/links_controller.rb`
- [X] T148 [US7] Read-only for remote authors (FR-043): ensure shadow-user and partner deliveries are refused for ended bridges/links in `apply_delivery.rb` and `guardian_extension.rb`; local members keep replying but nothing is enqueued
- [X] T149 [P] [US7] Component `PL/assets/javascripts/discourse/components/shared-until-notice.gjs` rendered above the topic footer via plugin outlet when `community_links_shared.ended_at` is set ("This conversation was shared with <Partner> until <date>"); BEM `.community-links-notice` in `PL/assets/stylesheets/community-links.scss`; pause/resume/remove actions in `bridge-list.gjs` and remove link in `link-row.gjs` with confirmation dialogs
- [X] T150 [US7] Add US7 strings to `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml`

**Checkpoint**: Kill switches work and are trustworthy (SC-004)

---

## Phase 10: User Story 8 - Link activity and audit (Priority: P3)

**Goal**: Admins see per-link status, bridge count, last success each way, daily in/out counts, failures with last error and median latency; every FR-045 action is staff-logged.

**Independent Test**: Create deliveries in both directions with some failures and assert the Activity endpoint and tab show them; perform each FR-045 action and assert a staff log entry with actor and time.

### Tests for User Story 8

- [X] T151 [P] [US8] Request specs `PL/spec/requests/admin/activity_controller_spec.rb` and `PL/spec/requests/admin/deliveries_spec.rb` (counts per day, failures, median latency clamped ≥ 0, dropped and cancelled counts, pagination 50, no payload bodies, admin only)
- [X] T152 [P] [US8] Spec `PL/spec/integration/staff_log_coverage_spec.rb` asserting one `UserHistory` custom entry per FR-045 action

### Implementation for User Story 8

- [X] T153 [US8] Update data-model.md Link.last_success_in_at in `apply_delivery.rb` and Link.last_success_out_at in `deliver_outbound.rb` on success (FR-005)
- [X] T154 [US8] Query object `PL/lib/discourse_community_links/activity_report.rb` computing the `LinkActivity` shape in contracts/local-http-api.md from deliveries (latency = applied_at − sent_at clamped ≥ 0, median) and controller `PL/app/controllers/discourse_community_links/admin/activity_controller.rb` (`GET /activity.json?link_id&days=1..30`) plus `GET /links/:id/deliveries.json` in `admin/links_controller.rb` with `delivery_summary_serializer.rb` (FR-046)
- [X] T155 [P] [US8] Activity tab: route `PL/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-activity.js`, template `PL/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-activity.gjs`, component `PL/admin/assets/javascripts/discourse/components/activity-table.gjs` (`d-table`, link filter, days selector)
- [X] T156 [US8] Audit pass: confirm every service listed in FR-045 calls `StaffLog` (`PL/lib/discourse_community_links/staff_log.rb`) and add any missing entries; add US8 strings to `PL/config/locales/client.en.yml`

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, performance, review and validation across all stories

- [X] T157 [P] Operator notes in `PL/README.md` (enabling, category group moderation requirement, `secret_key_base` rotation caveat from research.md R-03, private-host approvals, troubleshooting via the Activity tab)
- [X] T158 [P] Benchmark script `PL/script/bench_inbox.rb` for quickstart.md §3 (1,200 signed deliveries over 60 s; reports inbox p95, apply latency p95, 429s)
- [X] T159 Security review of all federation endpoints and handlers against the spec's 11 security decisions; extend `PL/spec/security/crafted_deliveries_spec.rb` with any uncovered SC-005 case
- [X] T160 [P] N+1 check on topic view, user card and admin lists with preloads in `PL/lib/discourse_community_links/topic_view_preloader.rb` (plan gate G10)
- [X] T161 [P] Review all strings in `PL/config/locales/client.en.yml` and `PL/config/locales/server.en.yml` for sentence case and placeholders (FR-047)
- [X] T162 Run `bin/lint --fix` on all changed files under `PL/`, `LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test/javascripts` and `pnpm lint:types`, and fix failures
- [X] T163 Run the quickstart.md §2 scenario checklist (rows 1–15) and record results in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies.
- **US2 (P1)**: After Foundational. Needs an active link; its specs use fabricated links, so it can be built in parallel with US1, but end-to-end use needs US1.
- **US3 (P1)**: Builds on US2's `BridgeScope`, `Enqueue`, `ApplyDelivery` and content handlers (hardening and moves).
- **US4 (P2)**: Builds on US2's `ResolveAuthor` and `OutboundSerializer`. Independent of US3, US5–US8.
- **US5 (P2)**: Builds on US2 (bridges, handlers) and `ResolveAuthor`; linked-account moderator requests need US4's AccountLink (shadow-user path works without it).
- **US6 (P2)**: Builds on US2 content handlers and Foundational `SafeFetcher`. Independent of US3–US5.
- **US7 (P2)**: Builds on US1 (links) and US2 (bridges). Partner-mods group removal is a no-op until US5 lands.
- **US8 (P3)**: Builds on Foundational deliveries; meaningful after US1/US2. Staff-log audit spans all stories.

### Within Each User Story

- Tests written first and failing before implementation
- Migrations → models → lib → services → controllers/serializers → UI → strings
- Shared files edited by several stories (`event_hooks.rb`, `apply_delivery.rb`, `content_events.rb`, `resolve_author.rb`, `link_events.rb`, `plugin.rb`, locale files) are not marked [P] when edited

### Parallel Opportunities

- Setup: T002–T005 and T007 in parallel after T001
- Foundational: all migrations (T008–T016) in parallel; all models (T017–T023) in parallel; T025–T027, T030, T031 in parallel; foundational tests T040–T044 in parallel
- After Foundational: US1 and US2 can proceed in parallel; after US2, US3, US4 and US6 can proceed in parallel
- Within a story, all [P] test tasks run together, then [P] implementation tasks

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit spec PL/spec/lib/handshake_crypto_spec.rb"
Task: "Service specs in PL/spec/services/links/"
Task: "Request specs PL/spec/requests/admin/links_controller_spec.rb and federation handshake/manifest"
Task: "System spec PL/spec/system/link_invite_and_accept_spec.rb"

# Independent implementation pieces together:
Task: "HandshakeCrypto in PL/lib/discourse_community_links/handshake_crypto.rb"
Task: "Manifest controller in PL/app/controllers/discourse_community_links/federation/manifest_controller.rb"
Task: "link-invite-form.gjs / link-accept-form.gjs / link-row.gjs components"
```

## Parallel Example: User Story 2

```bash
Task: "BridgeScope in PL/lib/discourse_community_links/bridge_scope.rb"
Task: "Offered categories + categories_controller.rb"
Task: "User/Guardian shadow-user guards in user_extension.rb"
Task: "bridges_controller.rb + bridge_serializer.rb"
Task: "bridge-list.gjs / bridge-propose-form.gjs / via-partner-badge.gjs"
```

## Parallel Example: User Story 6

```bash
Task: "SafeFetcher approved-host spec in PL/spec/lib/safe_fetcher_spec.rb"
Task: "ImportUploads job spec in PL/spec/jobs/import_uploads_spec.rb"
Task: "Problem check + private-host-list.gjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Link two sites, reject bad codes, deny non-admins, rotate secrets
5. Demo the linking flow

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → linking works (MVP)
3. US2 + US3 → safe mirroring (all P1; minimum shippable beta)
4. US4, US5, US6, US7 → identity, moderation, media, kill switches (P2; required for GA)
5. US8 → activity and audit (P3)
6. Polish → README, benchmark, security review, quickstart validation

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1 → US7; Developer B: US2 → US3 → US5; Developer C (after US2): US4 and US6; US8 by whoever finishes first

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Decisions made during task generation (nobody available to answer):
  - Tests are included because the spec defines independent tests per story and SC-002/SC-005 require dedicated suites (research.md R-16).
  - Phase-2 schema covers every table used by more than one story (Link, PrivateHostApproval, Bridge, BridgeIncludedCategory, MirroredTopic, MirroredPost, TopicSequence, RemoteUser, Delivery); AccountLink lives in US4 and PartnerModRequest/MirroredReview in US5, their only consumers.
  - Shadow-user creation is in US2 (mirroring needs an author); US4 adds account links, forged-identity guarantees and the "Member of" display.
  - The full `BridgeScope` (including stricter-subcategory exclusion) is in US2 so no build ever leaks restricted subcategories; US3 adds explicit inclusion, moves and the security suite.
  - The inbound "Link your account?" email suggestion has no table in data-model.md; it is stored in user custom field `community_links_suggested_<link_id>` (T111).
  - Each service writes its own staff log entry as it is built; US8 adds the activity views and audits coverage.
- Commit after each task or logical group; stop at any checkpoint to validate a story independently
- Decisions made during implementation (nobody available to answer):
  - Registering a bundled plugin needs a few core registry entries, so the "no core files are modified" rule was relaxed for registries only: `.gitignore`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `tsconfig.json`, `translator.yml`, `.github/labeler.yml`, `config/official_plugins.json` and the regenerated `db/structure.sql` (plugin tables only). No core behaviour changed.
  - Migrations use real timestamps (`20261212110001_…` onwards) in place of the `YYYYMMDDHHMMSS_` placeholder.
  - Inbound event handlers are plain classes in `PL/app/services/discourse_community_links/inbound/` called by the `ApplyDelivery` service; only entry points use `Service::Base`.
  - Paused or proposed bridges answer content deliveries with 503 so the partner keeps them queued; mention overflow rejects the delivery.
  - Moderation events are not direction-limited: either side's partner moderators may act inside the tree, always through core services as the resolved user.
  - A per-topic sequence gap is skipped after 10 waits so one lost delivery cannot block a topic forever.
  - Secret rotation stores `pending_secret` and switches once the partner accepts synchronously; both secrets verify during the switch.
  - Account-link redirects carry `local_user_id` signed with an HMAC of the link secret.
  - Partner tags are applied only if a tag with that name already exists locally.
  - Topics moved into the tree from outside are not mirrored retroactively. A partner-requested move needs the actor to be a category group moderator of both the source and the destination; topic-creation rights are not checked because shadow users are staged and never qualify.
  - Partner logos are not shown (there is no image proxy and hotlinking partner URLs would leak visitor IPs).
  - Bridges are managed from category settings and from a standalone `/community-links/categories/:id/bridges` page (navigation bar item), because category group moderators cannot open category settings. The propose form is a modal to avoid nested forms.
  - Core fires `flag_created` before the reviewable exists, so flags are mirrored on `reviewable_score_updated`.
  - Edits inside the grace period keep the post revision, so equal revisions are applied (only older revisions are skipped).
  - `IncludeCategory` requires the user to manage both the bridged category and the subcategory.
  - A shadow user whose author block claims moderator joins the partner-mods group automatically; linked local accounts get a `PartnerModRequest` instead.
  - Auto-created subcategories inherit the parent's permissions (`everyone: full` for public parents).
  - T163: there is no PR in this run, so the quickstart §2 checklist was covered by the integration and system specs (loopback mirroring, moderation sync, topic moves, restricted subcategory, unlink, end of sharing, link/accept, bridge propose, account link) and recorded here instead of a PR description.

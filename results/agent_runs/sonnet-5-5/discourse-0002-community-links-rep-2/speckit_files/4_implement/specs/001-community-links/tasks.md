---

description: "Task list for Community Links"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/federation-protocol.md, contracts/admin-api.md, quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) commits to RSpec, QUnit and a two-site integration spec. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US7) from spec.md
- All paths are relative to the repository root. `PLUGIN` = `plugins/discourse-community-links`.

## Conventions that apply to every task

- Migrations: load `.skills/discourse-migration` first. Services: `.skills/discourse-service-authoring` (`Service::Base`, no business logic in controllers). Frontend: `.skills/discourse-frontend-conventions`, ui-kit `d-*`, FormKit, BEM, sentence-case translatable strings. Admin pages: `.skills/discourse-admin-ui`. Site settings: `.skills/discourse-site-settings`.
- Constrained fields are cited as `data-model.md` + `Entity.field` (e.g. `data-model.md` `Link.handle`). The data-model is canonical. Tasks restate a constraint only when they add to it.
- **JSON:API Kit**: not used and not to be changed (plan.md, Constitution Check). If any task seems to need a Kit change, stop and ask `@discourse/dev-xp` (owner in `CODEOWNERS`: `@Flink`).
- Core comments and docs describe mechanisms and never name plugin features.
- Run `bin/lint --fix <changed files>` once when a phase is done.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton and settings

- [X] T001 Create plugin skeleton `PLUGIN/plugin.rb` (name, `enabled_site_setting :community_links_enabled`, engine mount, `require_relative` of `lib/community_links/engine.rb`), `PLUGIN/lib/community_links/engine.rb`, `PLUGIN/config/routes.rb` (empty route sets), `PLUGIN/package.json`, `PLUGIN/README.md`, modelled on `plugins/discourse-post-voting`
- [X] T002 [P] Add settings `community_links_enabled`, `community_links_max_links`, `community_links_max_upload_size_mb`, `community_links_backfill_topic_count` in `PLUGIN/config/settings.yml` (defaults and bounds per data-model.md "Site-level data"; FR-001, FR-002)
- [X] T003 [P] Create `PLUGIN/lib/community_links/site_setting_validators/enabled_validator.rb` (or the repo's validator location) that rejects enabling `community_links_enabled` unless `enable_category_group_moderation` is on, plus its spec `PLUGIN/spec/lib/enabled_validator_spec.rb` (FR-001)
- [X] T004 [P] Create locale files `PLUGIN/config/locales/server.en.yml` and `PLUGIN/config/locales/client.en.yml` with setting descriptions and the base keys (more keys are added by later tasks)
- [X] T005 [P] Add plugin fabricators `PLUGIN/spec/fabricators/community_links_fabricator.rb` (link, bridge, mirrored topic/post, remote user, delivery), filled in as models land

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, protocol and crypto libraries, SSRF core change, and shared test harness. No user story can start before this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core change (the only edit outside the plugin)

- [X] T006 Add a scoped, per-call allowance for approved internal hosts to `lib/final_destination/ssrf_detector.rb` (research R-04). Admin-blocked IP ranges still apply, no site-wide setting changes (FR-012). Comments describe the mechanism only
- [X] T007 Spec the allowance in `spec/lib/final_destination/ssrf_detector_spec.rb`: allowed only inside the scope, redirects re-validated, blocked ranges still blocked, no leakage after the block ends

### Migrations (one per table, each follows `.skills/discourse-migration`)

- [X] T008 [P] Migration `PLUGIN/db/migrate/*_create_community_links_links.rb` for `links` with every field and unique indexes in `data-model.md` `Link.*`, including `Link.handle`, `Link.status`, `Link.secret_ciphertext`, `Link.previous_secret_ciphertext`, `Link.previous_secret_expires_at`, `Link.match_by_email`, `Link.announced_hosts`, and the one-non-removed-link-per-`Link.partner_site_uid` rule
- [X] T009 [P] Migration `PLUGIN/db/migrate/*_create_community_links_invitations.rb` for `data-model.md` `Invitation.token_digest`, `Invitation.private_key_ciphertext`, `Invitation.expires_at`, `Invitation.consumed_at`, `Invitation.link_id`
- [X] T010 [P] Migration `PLUGIN/db/migrate/*_create_community_links_bridges.rb` for `data-model.md` `Bridge.direction`, `Bridge.status`, `Bridge.pause_reason`, `Bridge.remote_category_ref`, `Bridge.category_id` (nullable only after deletion), `Bridge.partner_mods_group_id`, and unique `(link_id, category_id)` among non-removed
- [X] T011 [P] Migration `PLUGIN/db/migrate/*_create_community_links_category_mappings.rb` for `data-model.md` `CategoryMapping.relative_path`, `CategoryMapping.local_category_id`, unique `(bridge_id, relative_path)`
- [X] T012 [P] Migration `PLUGIN/db/migrate/*_create_community_links_mirrored_topics.rb` for `data-model.md` `MirroredTopic.topic_id` (unique), `MirroredTopic.origin_topic_id` (unique with `origin_site_uid`), `MirroredTopic.state`, `MirroredTopic.retired_at`, `MirroredTopic.last_applied_seq`
- [X] T013 [P] Migration `PLUGIN/db/migrate/*_create_community_links_mirrored_posts.rb` for `data-model.md` `MirroredPost.post_id` (unique), `MirroredPost.origin_post_id` (unique with `origin_site_uid`), `MirroredPost.remote_user_id`, `MirroredPost.via_title`
- [X] T014 [P] Migration `PLUGIN/db/migrate/*_create_community_links_remote_users.rb` for `data-model.md` `RemoteUser.kind`, `RemoteUser.remote_user_id` (unique with `link_id`), `RemoteUser.user_id` (unique for shadow rows), `RemoteUser.is_partner_moderator`, `RemoteUser.remote_username`, `RemoteUser.remote_name`, `RemoteUser.remote_avatar_url`, `RemoteUser.remote_profile_url`
- [X] T015 [P] Migration `PLUGIN/db/migrate/*_create_community_links_deliveries.rb` for `data-model.md` `Delivery.delivery_id` (unique with `link_id`), `Delivery.direction`, `Delivery.status`, `Delivery.topic_key`, `Delivery.payload`, `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.last_error`, `Delivery.delivered_at`, `Delivery.applied_at`, and the indexes listed under "deliveries"

### Models

- [X] T016 [P] `PLUGIN/app/models/community_links/link.rb` with enum for `data-model.md` `Link.status`, validation of `Link.handle` and `Link.match_by_email`, terminal `removed` transition, non-removed count vs `community_links_max_links`, secret accessors via `CommunityLinks::Crypto::SecretBox` (never serialised), and its spec
- [X] T017 [P] `PLUGIN/app/models/community_links/invitation.rb` (`Invitation.expires_at` = created + 7 days, single use via `Invitation.consumed_at`) and its spec
- [X] T018 [P] `PLUGIN/app/models/community_links/bridge.rb` (enums for `Bridge.direction`, `Bridge.status`, `Bridge.pause_reason`, state machine, uniqueness, read-restricted category guard per FR-010) and its spec
- [X] T019 [P] `PLUGIN/app/models/community_links/category_mapping.rb` and `PLUGIN/app/models/community_links/mirrored_topic.rb` with specs
- [X] T020 [P] `PLUGIN/app/models/community_links/mirrored_post.rb`, `PLUGIN/app/models/community_links/remote_user.rb`, `PLUGIN/app/models/community_links/delivery.rb` with specs
- [X] T021 Wire up fabricators in `PLUGIN/spec/fabricators/community_links_fabricator.rb` for all models (depends on T016–T020)

### Protocol and crypto libraries

- [X] T022 [P] `PLUGIN/lib/community_links/crypto/secret_box.rb`: `ActiveSupport::MessageEncryptor` keyed from the site secret, for the `*_ciphertext` fields (research R-02) and spec
- [X] T023 [P] `PLUGIN/lib/community_links/crypto/handshake.rb`: X25519 key agreement plus HKDF producing the shared secret that is never displayed (FR-005, research R-02) and spec
- [X] T024 [P] `PLUGIN/lib/community_links/protocol/signer.rb` and `PLUGIN/lib/community_links/protocol/verifier.rb`: headers, canonical string, constant-time compare, current then unexpired previous secret, ±300 s window (contracts/federation-protocol.md "Authentication", FR-023) and specs
- [X] T025 [P] `PLUGIN/lib/community_links/protocol/envelope.rb` and `PLUGIN/lib/community_links/protocol/events.rb`: schema and per-event `data` allow-list, unknown keys rejected, no `cooked` field in any event (FR-019, contract "Compatibility") and specs
- [X] T026 [P] `PLUGIN/lib/community_links/current.rb`: thread-local "applying remote change" context used for echo prevention (FR-020, research R-08) and spec
- [X] T027 [P] `PLUGIN/lib/community_links/url_policy.rb`: per-link approved-host policy built on T006, including re-validation of redirects (FR-012) and spec
- [X] T028 Site identity: `PLUGIN/lib/community_links/site_identity.rb` that creates and reads `site_uid` in `PluginStore`, and wire it in `PLUGIN/plugin.rb`
- [X] T029 [P] `PLUGIN/lib/community_links/guardian_extension.rb` with `can_manage_community_links_bridge?` (admins and category moderation group members, requires `enable_category_group_moderation`) and spec
- [X] T030 [P] Staff action log registration for the nine `community_links_*` entries in contracts/admin-api.md, plus locale strings, in `PLUGIN/plugin.rb` and `PLUGIN/config/locales/server.en.yml` (FR-041)
- [X] T031 [P] Two-site test harness `PLUGIN/spec/support/two_site_peer.rb`: a signed-request stub built from the T024/T025 libraries, used by integration specs
- [X] T032 [P] Base controller `PLUGIN/app/controllers/community_links/inbox_controller.rb` skeleton with signature verification, status mapping per contract failure table (`401/410/409/200 duplicate/422/202`), and the public `GET manifest` route (FR-025), plus `PLUGIN/config/routes.rb` entries and a request spec `PLUGIN/spec/requests/community_links/manifest_spec.rb` (categories without group-restricted read access only, `Cache-Control: public, max-age=60`)

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - Link two sites (Priority: P1) 🎯 MVP

**Goal**: Two admins link their sites through a one-time code and an explicit confirmation step.

**Independent Test**: Create an invitation on site A and accept it on site B (two-site harness). Both link lists show the partner as active.

### Tests for User Story 1

- [X] T033 [P] [US1] Service specs for `InviteLink`, `PreviewInvitation`, `AcceptInvitation` in `PLUGIN/spec/services/community_links/` (code shown once, 7-day expiry, used/expired/wrong code refused, max-links refusal naming the limit, private-network flag)
- [X] T034 [P] [US1] Request specs for `handshake/preview` and `handshake/accept` (rate limit, 422 reasons, single use) in `PLUGIN/spec/requests/community_links/handshake_spec.rb`
- [X] T035 [P] [US1] Request spec for admin links endpoints (`GET/POST /links`, `/links/preview`, `/links/accept`, `PUT /links/:id`) in `PLUGIN/spec/requests/community_links/admin/links_spec.rb`
- [X] T036 [P] [US1] Integration spec for the full invite → accept flow in `PLUGIN/spec/integration/community_links/linking_spec.rb`
- [X] T037 [P] [US1] System spec with page object for the invite and accept wizard in `PLUGIN/spec/system/community_links/linking_spec.rb` and `PLUGIN/spec/system/page_objects/pages/community_links_admin.rb`

### Implementation for User Story 1

- [X] T038 [US1] `PLUGIN/app/services/community_links/invite_link.rb` (creates pending `Link` + `Invitation`, generates token and X25519 keys, enforces max links, logs `community_links_link_invited`; FR-003)
- [X] T039 [US1] `PLUGIN/app/services/community_links/preview_invitation.rb` (fetches the partner's preview through `FinalDestination` with `UrlPolicy`, flags private hosts, stores nothing; FR-004, FR-012)
- [X] T040 [US1] `PLUGIN/app/services/community_links/accept_invitation.rb` (requires explicit approved hosts, derives the secret, activates both sides, allocates a unique `Link.handle` per FR-008, logs `community_links_link_accepted` and `community_links_host_approved`)
- [X] T041 [US1] Handshake actions (`preview`, `accept`) in `PLUGIN/app/controllers/community_links/inbox_controller.rb`, rate limited, consuming the invitation single-use
- [X] T042 [US1] `PLUGIN/app/controllers/community_links/admin/links_controller.rb` (list, create `201`, preview, accept `201`, update `{match_by_email, approved_hosts}`), `PLUGIN/app/serializers/community_links/link_serializer.rb` (title, address, status, bridge count, last in/out delivery; never the secret; FR-006), routes
- [X] T043 [P] [US1] `PLUGIN/app/jobs/scheduled/community_links/expire_invitations.rb` marking pending links past 7 days `expired` and purging them (`data-model.md` `Link.status`)
- [X] T044 [US1] Admin UI: links list route/template and invite/accept wizard (FormKit, shows code once, shows partner title/logo/address and private-host confirmation) in `PLUGIN/admin/assets/javascripts/discourse/`, admin sidebar and `plugin.rb` admin route registration, styles in `PLUGIN/assets/stylesheets/community-links.scss`, strings in `PLUGIN/config/locales/client.en.yml`
- [X] T045 [P] [US1] QUnit rendering tests for the links list and wizard in `PLUGIN/test/javascripts/`

**Checkpoint**: US1 works alone. Two sites can be linked (MVP).

---

## Phase 4: User Story 2 - Bridge a category and backfill (Priority: P1)

**Goal**: Bridge managers propose and accept bridges, each side backfills recent topics in the chosen direction(s).

**Independent Test**: With an active link, propose on A, accept on B. The last topics appear on the receiving side(s).

### Tests for User Story 2

- [X] T046 [P] [US2] Service specs for `ProposeBridge`, `AcceptBridge`, `PauseBridge`, `ResumeBridge`, `RemoveBridge`, `Backfill` in `PLUGIN/spec/services/community_links/` (direction handling, restricted categories refused, one bridge per topic, backfill count 0 disables, closed topics included)
- [X] T047 [P] [US2] Request specs for the category-manager endpoints in `PLUGIN/spec/requests/community_links/bridges_spec.rb` (non-managers refused, `201/204` codes)
- [X] T048 [P] [US2] Spec for subcategory mapping (created on first use, later subcategories, restricted subcategories excluded) in `PLUGIN/spec/lib/community_links/category_mapper_spec.rb`
- [X] T049 [P] [US2] Integration spec for propose → accept → backfill in `PLUGIN/spec/integration/community_links/bridging_spec.rb`
- [X] T050 [P] [US2] System spec for the category settings tab in `PLUGIN/spec/system/community_links/bridges_spec.rb`

### Implementation for User Story 2

- [X] T051 [US2] `PLUGIN/lib/community_links/category_mapper.rb`: resolve and lazily create `CategoryMapping` rows for subcategories, skip read-restricted ones (FR-011; `data-model.md` `CategoryMapping.relative_path`, `CategoryMapping.local_category_id`)
- [X] T052 [US2] `PLUGIN/app/services/community_links/propose_bridge.rb` and `accept_bridge.rb`: manager policy, FR-010 restriction policy, one-bridge-per-topic, control events `bridge.propose`/`bridge.accept`, staff log, creation of the partner mods group hook (completed in US5)
- [X] T053 [US2] `PLUGIN/app/services/community_links/pause_bridge.rb`, `resume_bridge.rb`, `remove_bridge.rb` (manual pause reason per `data-model.md` `Bridge.pause_reason`, control events, staff log). Hold and release semantics are added in US6
- [X] T054 [US2] `PLUGIN/lib/community_links/inbound/appliers/control.rb` applying `bridge.*` control events from the partner, and the inbox route dispatch for them in `PLUGIN/app/controllers/community_links/inbox_controller.rb`
- [X] T055 [US2] `PLUGIN/app/services/community_links/backfill.rb` and `PLUGIN/app/jobs/regular/community_links/backfill.rb`: send the N most recent topics (with all posts) as `topic.created` in the chosen direction(s) (FR-013, research R-21), using the outbound pipeline from T066–T068
- [X] T056 [US2] `PLUGIN/app/controllers/community_links/bridges_controller.rb` and `PLUGIN/app/serializers/community_links/bridge_serializer.rb` for the contracts/admin-api.md category-manager endpoints, including offered partner categories per active link, routes
- [X] T057 [US2] Category settings tab (bridge list, propose form, incoming proposals, accept/pause/resume/remove) in `PLUGIN/assets/javascripts/discourse/`, registered through the category-settings plugin API, plus category serializer attribute `community_links_can_manage` in `PLUGIN/plugin.rb` and the matching category model `Fields` interface and type test (per CLAUDE.md "Model types follow the server")

**Checkpoint**: US1 + US2 work. Bridges exist and backfill. Live mirroring comes in US3.

> Note: T055 needs the outbound pipeline from US3 (T058–T061). Implement T055 after T061, or stub the sender and finish it then.

---

## Phase 5: User Story 3 - One conversation in two places (Priority: P1)

**Goal**: Posts, replies, edits, status changes, moves and deletes mirror both ways with stable topic identity, files re-hosted, no echo, and reliable delivery.

**Independent Test**: On a two-way bridge, run create → reply → edit → close → move → reply across two sites and compare posts, order and status.

### Tests for User Story 3

- [X] T058 [P] [US3] Specs for outbound capture and serializer (whispers, hidden posts, small actions, PMs never sent; no `cooked`; edits only for local origin) in `PLUGIN/spec/lib/community_links/outbound/capture_spec.rb` and `serializer_spec.rb`
- [X] T059 [P] [US3] Specs for each inbound applier in `PLUGIN/spec/lib/community_links/inbound/appliers/` (topic, post, status, move, delete): bypassed posting rules limited to FR-017, scope check per FR-021, origin-only edits, no echo
- [X] T060 [P] [US3] Service/job specs for `SendDelivery` and `ApplyDelivery` (backoff 1m…6h up to 7 days then `dropped`, `410` marks removed, `409` keeps retrying, missing parent retried 10 × 30 s then `failed`, per-topic `seq` ordering, dedup 30 days) in `PLUGIN/spec/services/community_links/` and `PLUGIN/spec/jobs/community_links/`
- [X] T061 [P] [US3] Request spec for `POST /community-links/v1/inbox` covering every row of the failure table and forged/tampered/replayed/out-of-bridge deliveries in `PLUGIN/spec/requests/community_links/inbox_spec.rb`
- [X] T062 [P] [US3] Media specs for `Importer` and `OutboundUrl` (host allow-list, 3 redirects, 30 s timeout, size and file-type rules, failure keeps the original URL and records the error, secure uploads via signed files URL) in `PLUGIN/spec/lib/community_links/media/`
- [X] T063 [P] [US3] Request spec for `GET /community-links/v1/files/:sha1` (signed, 404 unless referenced on an active bridge, visibility unchanged) in `PLUGIN/spec/requests/community_links/files_spec.rb`
- [X] T064 [P] [US3] Two-site integration spec for the full conversation lifecycle including moves out of and back into the tree, in `PLUGIN/spec/integration/community_links/conversation_spec.rb` (SC-004)
- [X] T065 [P] [US3] Spec for `PostAlerterExtension` (group mentions from remote authors do not notify the group, individual mentions do; FR-022) in `PLUGIN/spec/lib/community_links/post_alerter_extension_spec.rb`

### Implementation for User Story 3

- [X] T066 [US3] `PLUGIN/lib/community_links/outbound/serializer.rb`: build event `data` from topics/posts per the allow-list in contracts/federation-protocol.md, raw text only, `category_path` or `outside_tree`, uploads list, author block without email addresses (FR-029)
- [X] T067 [US3] `PLUGIN/lib/community_links/outbound/capture.rb` plus event hooks in `PLUGIN/plugin.rb` (post created/edited/destroyed/recovered, topic status, category change): skip when `CommunityLinks::Current` marks a remote apply, skip non-mirrorable content (FR-015, FR-020), skip paused/removed bridges, write `Delivery` rows with `topic_key` and `seq`
- [X] T068 [US3] `PLUGIN/app/services/community_links/send_delivery.rb` and `PLUGIN/app/jobs/regular/community_links/deliver.rb`: sign and POST, backoff schedule, `410` → bridge/link removed locally, per-topic ordering, update `Link.last_delivery_out_at` (FR-023, FR-024)
- [X] T069 [US3] Inbound persistence in `PLUGIN/app/controllers/community_links/inbox_controller.rb`: verify, validate envelope, check link/bridge status and direction, dedupe by `delivery_id`, persist, enqueue, answer `202` before applying (FR-023, FR-039). Update `Link.last_delivery_in_at`
- [X] T070 [US3] `PLUGIN/app/services/community_links/apply_delivery.rb` and `PLUGIN/app/jobs/regular/community_links/apply.rb` in the `low` queue: per-topic ordering by `MirroredTopic.last_applied_seq`, retry for missing parents, scope check against the named bridge (FR-021, FR-043), wraps work in `CommunityLinks::Current`
- [X] T071 [P] [US3] `PLUGIN/lib/community_links/inbound/appliers/topic.rb` and `post.rb`: create/edit via `TopicCreator`/`PostCreator`/`PostRevisor` with only the FR-017 bypasses, stable `(origin site, origin topic id)` key in `MirroredTopic`/`MirroredPost` (FR-016, FR-018), raw rendered locally (FR-019)
- [X] T072 [P] [US3] `PLUGIN/lib/community_links/inbound/appliers/status.rb`, `move.rb`, `delete.rb`: closed/pinned/unlisted/archived, moves in/out/back into the tree, delete and recover, with origin-or-moderator authorisation (FR-014, FR-021)
- [X] T073 [P] [US3] `PLUGIN/lib/community_links/media/importer.rb` (via `FinalDestination`, `UploadCreator`, `FileHelper`, `UrlPolicy`; FR-035, FR-036) and `PLUGIN/lib/community_links/media/outbound_url.rb` (signed files URL for secure uploads; FR-037)
- [X] T074 [US3] `files/:sha1` action in `PLUGIN/app/controllers/community_links/inbox_controller.rb` (depends on T073)
- [X] T075 [P] [US3] `PLUGIN/lib/community_links/post_alerter_extension.rb` prepended in `PLUGIN/plugin.rb` (FR-022)
- [X] T076 [US3] Identity stub for this phase: `PLUGIN/lib/community_links/identity/shadow_user.rb` minimal resolve-or-create used by appliers. Completed in US4 (depends on T071)
- [X] T077 [P] [US3] Frontend: "via <partner>" marker on posts (post serializer `community_links_via`, `PLUGIN/assets/javascripts/discourse/`), the matching post model `Fields` interface and type test (FR-030, contracts/admin-api.md serializer additions)

**Checkpoint**: Two-way mirroring works end to end. P1 stories are complete (MVP).

---

## Phase 6: User Story 4 - One identity per site (Priority: P2)

**Goal**: Shadow users, plus optional privacy-preserving email matching.

**Independent Test**: A post from an unknown remote author creates a reusable shadow user. A post from an author whose confirmed email hash matches a local member is authored by that member.

### Tests for User Story 4

- [X] T079 [P] [US4] Specs for `Identity::ShadowUser` (one per link+remote user, `<partner-username>.<link-handle>`, deterministic unique username on collisions or reserved names, no email, inactive, no login/reset/PM) in `PLUGIN/spec/lib/community_links/identity/shadow_user_spec.rb`
- [X] T080 [P] [US4] Specs for `Identity::EmailMatcher` (off by default, confirmed emails only, staff/suspended/silenced/inactive fall back to shadow, re-evaluated each delivery) in `PLUGIN/spec/lib/community_links/identity/email_matcher_spec.rb`
- [X] T081 [P] [US4] Request specs for blocked shadow-user login, password reset and PM in `PLUGIN/spec/requests/community_links/shadow_user_restrictions_spec.rb`
- [X] T082 [P] [US4] QUnit test for the "Member of <partner>" user card note in `PLUGIN/test/javascripts/`

### Implementation for User Story 4

- [X] T083 [US4] Complete `PLUGIN/lib/community_links/identity/shadow_user.rb` (FR-027; `data-model.md` `RemoteUser.kind`, `RemoteUser.remote_username`, `RemoteUser.remote_name`, `RemoteUser.remote_avatar_url`, `RemoteUser.remote_profile_url`), with avatar fetched through `UrlPolicy`
- [X] T084 [US4] `PLUGIN/lib/community_links/identity/email_matcher.rb` (FR-028, FR-029) and wire `Link.match_by_email` into the resolver used by the post applier
- [X] T085 [US4] Block login, password reset and private messages for shadow users (Guardian/session hooks in `PLUGIN/plugin.rb`, `PLUGIN/lib/community_links/guardian_extension.rb`) and ensure no mail is sent to them
- [X] T086 [P] [US4] User card serializer `community_links_remote` and the "Member of <partner>" note in `PLUGIN/assets/javascripts/discourse/`, with the user model `Fields` interface and type test
- [X] T087 [P] [US4] Admin UI toggle for `Link.match_by_email` on the link detail in `PLUGIN/admin/assets/javascripts/discourse/`

**Checkpoint**: US4 independent of US5–US7.

---

## Phase 7: User Story 5 - Moderation travels (Priority: P2)

**Goal**: Partner moderators act through a staff-only group, and flags are shared without identifying the reporter.

**Independent Test**: A partner moderator's post adds their account to the bridge group. They can then moderate our mirrored topic. A flag on one side creates and resolves a review item on both.

### Tests for User Story 5

- [X] T088 [P] [US5] Specs for `Identity::ModeratorGroup` (group created with no owners and added as category moderation group, add/remove on `moderator` flag, staff never added, emptied on removal) in `PLUGIN/spec/lib/community_links/identity/moderator_group_spec.rb`
- [X] T089 [P] [US5] Specs for `Inbound::Appliers::Flag` and the outbound flag hook (no reporter data, resolving resolves both) in `PLUGIN/spec/lib/community_links/inbound/appliers/flag_spec.rb`
- [X] T090 [P] [US5] Integration spec for moderator actions mirrored back, and for partner-moderator edits sent to the origin, in `PLUGIN/spec/integration/community_links/moderation_spec.rb`

### Implementation for User Story 5

- [X] T091 [US5] `PLUGIN/lib/community_links/identity/moderator_group.rb`: create `<category-slug>-partner-mods` on activation (FR-031), sync membership from `RemoteUser.is_partner_moderator` (FR-032), clear it on removal. Call it from `AcceptBridge` (T052) and from the post applier
- [X] T092 [US5] Outbound moderator actions: set `actor{moderator}` in `PLUGIN/lib/community_links/outbound/serializer.rb` and accept actions by group members on mirrored topics in `PLUGIN/lib/community_links/inbound/appliers/status.rb`, `move.rb` and `delete.rb` (FR-033)
- [X] T093 [US5] `PLUGIN/lib/community_links/inbound/appliers/flag.rb` plus outbound hooks for `flag.created` and `flag.resolved` using core `Reviewable` without reporter identity (FR-034, research R-13)
- [X] T094 [P] [US5] Detect "category group moderation disabled later" and restricted-category changes: pause the bridge with the right `Bridge.pause_reason`, notify managers and warn admins, in `PLUGIN/lib/community_links/category_watcher.rb` and the hooks in `PLUGIN/plugin.rb`. Also remove the bridge when the category is deleted (spec Edge Cases, FR-010)
- [X] T095 [P] [US5] Spec for T094 in `PLUGIN/spec/lib/community_links/category_watcher_spec.rb`

**Checkpoint**: US5 independent of US6–US7.

---

## Phase 8: User Story 6 - Pause, remove and unlink with immediate effect (Priority: P2)

**Goal**: Pause, remove and unlink take effect immediately, mirrored topics stay readable but read-only for remote authors.

**Independent Test**: Remove a link on one side. Sends stop, later partner deliveries are rejected, and the notice shows on both sides.

### Tests for User Story 6

- [X] T096 [P] [US6] Service specs for `RemoveLink` (cancels outstanding sends, retires topics, empties groups, signed `link.removed` notice) and for hold/release on pause in `PLUGIN/spec/services/community_links/`
- [X] T097 [P] [US6] Request spec: deliveries after removal are rejected regardless of claimed timestamps (FR-039, SC-006) in `PLUGIN/spec/requests/community_links/removed_link_spec.rb`
- [X] T098 [P] [US6] Job spec for `ReleaseHeld` (held changes sent on resume within 7 days, older dropped) in `PLUGIN/spec/jobs/community_links/release_held_spec.rb`
- [X] T099 [P] [US6] Integration spec for unlink on one side, notice on both, and the read-only guard in `PLUGIN/spec/integration/community_links/unlink_spec.rb`
- [X] T100 [P] [US6] QUnit test for the retired-topic notice in `PLUGIN/test/javascripts/`

### Implementation for User Story 6

- [X] T101 [US6] `PLUGIN/app/services/community_links/remove_link.rb` and `DELETE /links/:id` in `PLUGIN/app/controllers/community_links/admin/links_controller.rb` (immediate, `204`, staff log `community_links_link_removed`; FR-038)
- [X] T102 [US6] Apply `link.removed` and `bridge.remove` on the receiving side in `PLUGIN/lib/community_links/inbound/appliers/control.rb`: stop bridges, cancel sends, set `MirroredTopic.state` to `retired` with `retired_at`
- [X] T103 [US6] Hold changes on paused bridges and release them on resume: set `Delivery.status` to `held` in `PLUGIN/lib/community_links/outbound/capture.rb`, and add `PLUGIN/app/jobs/scheduled/community_links/release_held.rb` and resume handling in `resume_bridge.rb` (FR-040)
- [X] T104 [US6] Read-only guard for retired topics against remote authors (Guardian or post validation hook in `PLUGIN/plugin.rb`) and the `community_links_retired` topic view serializer attribute (contracts/admin-api.md)
- [X] T105 [P] [US6] Retired-topic notice component and styles in `PLUGIN/assets/javascripts/discourse/` and `PLUGIN/assets/stylesheets/community-links.scss`, with topic model `Fields` interface and type test
- [X] T106 [P] [US6] Remove-link action with confirmation dialog in the admin UI in `PLUGIN/admin/assets/javascripts/discourse/`

**Checkpoint**: US6 independent of US7.

---

## Phase 9: User Story 7 - Secret rotation and activity monitoring (Priority: P3)

**Goal**: Rotate secrets with a 24-hour overlap, see activity, and audit admin actions.

**Independent Test**: Rotate a secret. Old-secret deliveries pass for 24 hours and fail afterwards. Every admin action leaves a staff log entry.

### Tests for User Story 7

- [X] T107 [P] [US7] Service and request specs for `RotateSecret` (`POST /links/:id/rotate_secret` returns `204`, previous secret accepted until `Link.previous_secret_expires_at`, rejected afterwards) in `PLUGIN/spec/services/community_links/rotate_secret_spec.rb`
- [X] T108 [P] [US7] Request spec for `GET /admin/plugins/community-links/activity` (daily in/out, failures with `last_error`, median latency, `days` ≤ 30) in `PLUGIN/spec/requests/community_links/admin/activity_spec.rb`
- [X] T109 [P] [US7] Spec asserting each of the nine staff-log actions is recorded (FR-041) in `PLUGIN/spec/integration/community_links/staff_log_spec.rb`
- [X] T110 [P] [US7] Job specs for `PurgeDeliveries` (30 days) and `RefreshManifests` (daily; new private hosts become `pending`, never reachable until approved; FR-012, FR-025) in `PLUGIN/spec/jobs/community_links/`

### Implementation for User Story 7

- [X] T111 [US7] `PLUGIN/app/services/community_links/rotate_secret.rb` and its route and controller action (re-runs key agreement over a signed request, FR-007)
- [X] T112 [US7] `PLUGIN/app/controllers/community_links/admin/activity_controller.rb` and `PLUGIN/app/serializers/community_links/activity_serializer.rb` (FR-042)
- [X] T113 [P] [US7] `PLUGIN/app/jobs/scheduled/community_links/purge_deliveries.rb` (30-day retention) and `refresh_manifests.rb` (daily refresh, update `Link.announced_hosts` with `approval: pending` for new private hosts)
- [X] T114 [US7] `ApproveHosts` service in `PLUGIN/app/services/community_links/approve_hosts.rb`, used by `PUT /links/:id` from T042, logging `community_links_host_approved` (FR-012)
- [X] T115 [P] [US7] Admin UI: Activity page and rotate-secret action, host approval UI in `PLUGIN/admin/assets/javascripts/discourse/`, with `d-table`, empty states and translations

**Checkpoint**: All user stories functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T116 [P] Security review of the protocol surface: constant-time compare, replay, body size limits, unknown keys, SSRF paths, rate limits (spec SC-007), notes added to `specs/001-community-links/research.md` only if a decision changes
- [X] T117 [P] Performance check: 20 inbound deliveries/s with `low` queue application (FR-043, SC-008) via a benchmark spec `PLUGIN/spec/performance/inbox_throughput_spec.rb` (or documented manual run)
- [X] T118 [P] Developer documentation `PLUGIN/README.md` and, if the docs folder has a plugin section, `docs/` page describing setup and the protocol by reference to the contracts
- [X] T119 [P] Accessibility and i18n pass over all UI strings (sentence case, placeholders instead of split strings) in `PLUGIN/config/locales/client.en.yml`
- [ ] T120 (partial, see note) Run `bin/lint --fix` on all changed files, `bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test`, and `pnpm lint:types`
- [ ] T121 (not run, see note) Run the scenarios in `specs/001-community-links/quickstart.md` end to end and fix gaps

> **Implementation note (T120/T121)**: the sandbox has no PostgreSQL or Redis and no repository Ruby/bundle, so `bin/rspec`, `bin/qunit`, `pnpm lint:types` (the TypeScript content mapper cannot start `node` there) and the quickstart scenarios could not be run. Done instead: `ruby -c` on every Ruby file, `stree` (repo `.streerc`) on all Ruby files, `eslint`, `prettier` and `stylelint` on the plugin's frontend files. Run the remaining commands on a full dev environment before merging.
>
> **Decisions made while implementing** (contract changes recorded in `contracts/federation-protocol.md`): added `POST /community-links/v1/rotate` for secret rotation, and optional `origin_site_uid` / `reply_to_origin_site_uid` on post references so post ids from two sites cannot collide. Media downloads use `FileHelper.download`, which follows up to 5 redirects (the spec asks for 3).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (10)**
- Within Phase 2: T006–T007 (core) and T008–T015 (migrations) are independent. Models T016–T020 need their migrations. T021 needs the models. T032 needs T024–T025.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. No other story needed.
- **US2 (P1)**: after Phase 2 and needs an active link (US1 services, or fabricated links in tests). T055 (backfill) needs the outbound pipeline from US3 (T066–T068).
- **US3 (P1)**: after Phase 2. Needs bridges (US2) to exist. Tests can use fabricated bridges.
- **US4 (P2)**: extends T071/T076 from US3.
- **US5 (P2)**: extends `AcceptBridge` (T052) and appliers (US3).
- **US6 (P2)**: extends capture (T067) and control applier (T054).
- **US7 (P3)**: extends link services and delivery records. Otherwise independent.

### Within Each Story

- Tests first and failing, then models/libs, services, controllers, UI.
- Story complete before the next priority unless staffed in parallel.

### Parallel Opportunities

- Phase 2: T008–T015 together, then T016–T020 together, then T022–T027 and T029–T031 together.
- Each story: all `[P]` test tasks together, then `[P]` appliers/UI tasks together.
- After Phase 2, US1 and US3 library work (US3 T066, T071–T073) can be done in parallel by different people.

### Parallel Example: Foundational migrations

```bash
Task: "Migration for links in PLUGIN/db/migrate/*_create_community_links_links.rb"
Task: "Migration for bridges in PLUGIN/db/migrate/*_create_community_links_bridges.rb"
Task: "Migration for deliveries in PLUGIN/db/migrate/*_create_community_links_deliveries.rb"
```

### Parallel Example: User Story 3 appliers

```bash
Task: "Topic and post appliers in PLUGIN/lib/community_links/inbound/appliers/{topic,post}.rb"
Task: "Status, move, delete appliers in PLUGIN/lib/community_links/inbound/appliers/"
Task: "Media importer in PLUGIN/lib/community_links/media/importer.rb"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational.
2. US1 (linking), validate independently.
3. US2 and US3 together form the shippable core (P1): bridge, backfill, live mirroring. **Stop and validate** with the two-site integration spec (T064, SC-004).
4. Beta scope = P1 plus US4 and US6 (identity and exit control are trust features). US5 and US7 can follow.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → US2 → US3 → demo (MVP)
3. US4 → US5 → US6 → trust and moderation
4. US7 → operations
5. Polish and quickstart validation

### Parallel Team Strategy

After Phase 2: Dev A takes US1 then US7, Dev B takes US2 then US5, Dev C takes US3 then US4 and US6.

---

## Notes

- [P] tasks touch different files and have no unfinished dependencies.
- Core is touched by exactly one task group (T006–T007). Any other core change must be raised before doing it.
- Commit after each task or logical group.

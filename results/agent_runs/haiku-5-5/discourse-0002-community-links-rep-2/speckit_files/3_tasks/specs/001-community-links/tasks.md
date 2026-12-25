# Tasks: Community Links — bridged categories between communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/partner-link-api.md, quickstart.md

**Tests**: Test tasks are included. plan.md (Testing), quickstart.md (Automated checks) and research.md (D6, D8, D10 verification steps) require RSpec and QUnit coverage, so they are treated as requested. Each story's tests are written first and must fail before the implementation tasks for that story.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Plugin root**: `plugins/discourse-community-links/` (all plugin file paths are given in full).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US7 map to spec.md user stories; Setup, Foundational and Polish tasks have no story label
- Field citations use `data-model.md` `Entity.field` and are the canonical source for constraints

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, settings, locales and routing shell

- [ ] T001 Create plugin skeleton `plugins/discourse-community-links/about.json` and `plugins/discourse-community-links/plugin.rb` with `enabled_site_setting :community_links_enabled` and requires for `lib/community_links/`; wiring only, per plan.md Source Code
- [ ] T002 [P] Define settings in `plugins/discourse-community-links/config/settings.yml`: `community_links_enabled` (default false, validator requires `enable_category_group_moderation`, FR-041/FR-042), `community_links_max_links` (default 10, FR-001), `community_links_upload_max_mb` (default 25, max 100, FR-032), `community_links_backfill_count` (default 30, 0 disables, FR-013); follow `.skills/discourse-site-settings`
- [ ] T003 [P] Create locale scaffolding `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with sentence-case keys and placeholders for partner title and end date (no split strings)
- [ ] T004 [P] Create `plugins/discourse-community-links/assets/stylesheets/community-links.scss` using BEM `community-links-*` naming and register it with `register_asset` in `plugins/discourse-community-links/plugin.rb`
- [ ] T005 [P] Create `plugins/discourse-community-links/config/routes.rb` with two scopes: admin JSON under `/community-links/` and signed site-to-site API under `/community-links/` (paths per contracts/partner-link-api.md), and mount it from `plugins/discourse-community-links/plugin.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, signing, outbound/inbound transport and identity primitives that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core change (only one allowed, research D6)

- [ ] T006 Add an opt-in per-call allowance `allowed_private_hosts:` to `lib/final_destination.rb` that permits private addresses only for the hostnames listed in that call, re-checked on every redirect hop; no site setting, default behaviour unchanged (FR-034, FR-036); do not change `lib/final_destination/ssrf_detector.rb` behaviour for other addresses
- [ ] T007 [P] Extend `spec/lib/final_destination_spec.rb` with allowance tests: listed private host connects, unlisted private address refused, redirect to unlisted private address refused, and existing behaviour unchanged (research D6 verification step)

### Schema (`.skills/discourse-migration`)

- [ ] T008 Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_links.rb` for `community_links_links`, `community_links_upload_hosts` and `community_links_invitations` with the columns and indexes in data-model.md (Link, Upload host, Invitation)
- [ ] T009 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_bridges.rb` for `community_links_bridges`, `community_links_mirrored_topics` and `community_links_mirrored_posts` with the unique indexes in data-model.md (Bridge, Mirrored topic, Mirrored post)
- [ ] T010 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_identities_and_deliveries.rb` for `community_links_remote_identities`, `community_links_email_fingerprints` and `community_links_deliveries`, including unique (`link_id`, `direction`, `delivery_id`) and `created_at` index for the 30-day purge (data-model.md Remote identity, Email fingerprint, Delivery)

### Models (`app/models/community_links/`)

- [ ] T011 Create `plugins/discourse-community-links/app/models/community_links/link.rb`: `Link.status` (`pending`, `active`, `removed`); `Link.handle` generated once, 2–8 lowercase alphanumerics, unique per site; `Link.secret_current`, `Link.secret_previous` and `Link.fingerprint_key` encrypted with `ActiveSupport::MessageEncryptor`; associations to bridges, upload hosts and deliveries (data-model.md `Link.handle`, `Link.status`, `Link.secret_current`, `Link.partner_base_url`)
- [ ] T012 [P] Create `plugins/discourse-community-links/app/models/community_links/upload_host.rb` (data-model.md `Upload host.host`, `Upload host.scheme_allowed_http`; unique per link) and `plugins/discourse-community-links/app/models/community_links/invitation.rb` (data-model.md `Invitation.code_digest`, `Invitation.expires_at`, `Invitation.status`; raw code never stored)
- [ ] T013 [P] Create `plugins/discourse-community-links/app/models/community_links/bridge.rb` with `Bridge.direction` (`two_way` default, `receive_only`, `send_only`), `Bridge.status` (`proposed`, `active`, `paused`, `removed`), `Bridge.backfill_count` default 30, and the one-non-removed-bridge-per-link-and-category rule (data-model.md Bridge)
- [ ] T014 [P] Create `plugins/discourse-community-links/app/models/community_links/mirrored_topic.rb` (`Mirrored topic.origin`, `Mirrored topic.origin_topic_ref`, `Mirrored topic.next_sequence`, `Mirrored topic.removed_notice_at`, unique `topic_id`) and `plugins/discourse-community-links/app/models/community_links/mirrored_post.rb` (`Mirrored post.origin`, `Mirrored post.origin_post_ref`)
- [ ] T015 [P] Create `plugins/discourse-community-links/app/models/community_links/remote_identity.rb` (`Remote identity.partner_user_ref`, unique per link), `plugins/discourse-community-links/app/models/community_links/email_fingerprint.rb` (`Email fingerprint.fingerprint`, unique per link and user) and `plugins/discourse-community-links/app/models/community_links/delivery.rb` (`Delivery.item_type` and `Delivery.status` enums, `Delivery.delivery_id`, `Delivery.attempts`, `Delivery.next_attempt_at`)

### Protocol helpers (`lib/community_links/`)

- [ ] T016 Create `plugins/discourse-community-links/lib/community_links/signing.rb`: `HMAC-SHA256` over `timestamp.nonce.raw_body` as hex, constant-time comparison, ±5 minute skew, accepts the previous secret only while `Link.secret_previous_expires_at` is in the future (data-model.md `Link.secret_previous_expires_at`; FR-005; contracts "Signature")
- [ ] T017 [P] Create `plugins/discourse-community-links/lib/community_links/fingerprint.rb`: `HMAC-SHA256(Link.fingerprint_key, lowercased primary email)`; the raw email is never persisted, logged or sent (FR-025; data-model.md `Email fingerprint.fingerprint`)
- [ ] T018 [P] Create `plugins/discourse-community-links/lib/community_links/manifest.rb` to build and parse this site's manifest (`partner_site_id`, `title`, `logo_url`, `base_url`, `upload_hosts` with `allow_http`, `protocol_version`, `generated_at`) per contracts/partner-link-api.md
- [ ] T019 [P] Create `plugins/discourse-community-links/lib/community_links/backoff.rb`: delay `min(60 s × 2^(attempts-1), 6 h)` and the 7-day give-up point measured from first attempt (research D3; FR-022; data-model.md `Delivery.attempts`)
- [ ] T020 [P] Create `plugins/discourse-community-links/lib/community_links/guardian_extension.rb` with `can_manage_community_links?` (site admins only, FR-006) and `can_manage_bridge?(category)` (category moderators and admins, FR-007); register it from `plugins/discourse-community-links/plugin.rb`

### Transport

- [ ] T021 Create `plugins/discourse-community-links/app/services/community_links/outbound/send_delivery.rb` (`Service::Base`): signed POST through `FinalDestination` with `allowed_private_hosts` set to the link's announced hosts (FR-036); maps responses per contracts "Response to unreachable sender requests" (2xx and 202 → `sent`; 410 → bridge `removed`; 401/403 → `failed`; network, 429, 5xx → retry); refuses to send when `Link.status` is `removed` (FR-038); records `Delivery.last_error`
- [ ] T022 [P] Create `plugins/discourse-community-links/app/jobs/regular/community_links_deliver.rb` (send one delivery now, 30 s target) and `plugins/discourse-community-links/app/jobs/scheduled/community_links_retry_deliveries.rb` (per-minute poller for due `Delivery.next_attempt_at`; marks `Delivery.status` `failed` after 7 days, FR-022)
- [ ] T023 Create `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb` for item intake: no session and no CSRF filter; signature verified by `lib/community_links/signing.rb`; `401`, `403`, `404`, `413`, `422` and `429` per contracts "Errors"; skips session and CSRF filters only for this controller
- [ ] T024 Create `plugins/discourse-community-links/app/services/community_links/inbound/receive_item.rb` (`Service::Base`): dedupes on (`link_id`, `direction`, `delivery_id`) and answers `duplicate` for a repeat (FR-021; data-model.md `Delivery.status`); stores a `received` `Delivery`; enqueues the apply job; answers `queued`
- [ ] T025 Create `plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb`: takes `DistributedMutex` keyed by link and origin topic ref (research D4); dispatches on `Delivery.item_type` to `app/services/community_links/inbound/apply_*.rb` handlers added by each story

### Identity primitive

- [ ] T026 Create `plugins/discourse-community-links/app/services/community_links/identity/resolve_author.rb` (`Service::Base`): get-or-create the remote identity per (link, `Remote identity.partner_user_ref`) as a staged user with username `<partner-username>.<Link.handle>`, no `UserEmail` row, partner display name and avatar refreshed from each item, and profile note "Member of [partner title]" linking `partner_profile_url` (FR-023, FR-024; data-model.md Remote identity, `Link.handle`). Matching by fingerprint is added in US4.

**Checkpoint**: Foundation ready. Signing, transport, dedupe, and the remote identity primitive exist. User story work can begin.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: A site administrator invites a partner, the partner's administrator enters the one-time code, sees the partner's title, logo and base address, confirms, and both sides hold an active link. The secret can be rotated, and only administrators can do these actions.

**Independent Test**: With two test sites, create an invitation on site A, accept it on site B, confirm, and verify both sites show the link as active with the partner's title and base address.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T027 [P] [US1] Request spec `plugins/discourse-community-links/spec/requests/community_links/admin/links_controller_spec.rb`: non-admins refused for invite, accept, remove and rotate (FR-006, US1 AS5); invitation creation refused at `community_links_max_links` (FR-001)
- [ ] T028 [P] [US1] Service spec `plugins/discourse-community-links/spec/services/community_links/link/invite_spec.rb`: only `Invitation.code_digest` stored, code shown once, `Invitation.expires_at` is 7 days out, `Invitation.status` `open` (FR-002)
- [ ] T029 [P] [US1] Request spec `plugins/discourse-community-links/spec/requests/community_links/inbound_handshake_spec.rb`: a used or expired code is refused and creates no link (US1 AS4); confirm makes both sides `active`; rotate keeps the previous secret until `Link.secret_previous_expires_at` (FR-005)
- [ ] T030 [P] [US1] QUnit test `plugins/discourse-community-links/test/javascripts/components/admin/community-links-accept-form-test.js`: partner title, logo and base address are shown and nothing is stored before explicit confirm (FR-003)

### Implementation for User Story 1

- [ ] T031 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/invite.rb` (`Service::Base`): enforces `community_links_max_links` over non-removed links (FR-001); generates a code of at least 32 characters; stores `Invitation.code_digest`; sets `Invitation.expires_at` to 7 days out; logs "link invited" with `StaffActionLogger` (FR-044)
- [ ] T032 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/accept_code.rb` (`Service::Base`): finds the digest with `Invitation.status` `open` and unexpired; fetches the inviter's manifest through the outbound client; returns title, logo and base address for confirmation without storing a `Link` (FR-003)
- [ ] T033 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/confirm.rb` (`Service::Base`): on explicit confirmation stores the `Link` with encrypted `Link.secret_current` and `Link.fingerprint_key`, sets `Link.status` to `active` once the partner confirms, marks the invitation used (`Invitation.status` `used`, `Invitation.used_at`), logs "link accepted", and sends the signed `links/confirm` request (FR-002, FR-003)
- [ ] T034 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/rotate_secret.rb` (`Service::Base`): new `Link.secret_current`; previous secret kept with `Link.secret_previous_expires_at` 24 hours out (FR-005); sends the signed `links/rotate` notice; logs "secret rotated" (FR-044)
- [ ] T035 [US1] Create `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`: index, create invitation, accept preview, confirm, rotate and remove (remove is guarded here; behaviour is in US5); authorise with `can_manage_community_links?` (FR-006); status codes per CLAUDE.md HTTP Response Codes (`201` with the code on create)
- [ ] T036 [US1] Create `plugins/discourse-community-links/app/serializers/community_links/link_serializer.rb` with partner title, base address, `Link.status`, bridge count, and `Link.last_delivered_in_at` and `Link.last_delivered_out_at` (FR-004)
- [ ] T037 [US1] Add the signed handshake endpoints to `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb`: public rate-limited `GET manifest`, `POST invitations/accept`, `POST links/confirm`, `POST links/rotate`, and `POST links/remove` (signature-verified; removal behaviour in US5) per contracts "Link handshake"
- [ ] T038 [US1] Create the admin route and template under `plugins/discourse-community-links/assets/javascripts/discourse/routes/` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/` following `discourse-admin-ui` (`DPageHeader`, `AdminConfigAreaCard`, empty state)
- [ ] T039 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-link-list.gjs`: partner title, base address, status, bridge count, last delivery in and out per link, in a `d-table` with an empty state (FR-004)
- [ ] T040 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-invite-form.gjs` with FormKit (partner base address, display name); shows the code once and not again on reload (FR-002)
- [ ] T041 [US1] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-accept-form.gjs` with FormKit: code entry, then partner title, logo and base address with an explicit confirm button before anything is stored (FR-003)

**Checkpoint**: User Story 1 is functional. Two sites can link, confirm, rotate and show link status.

---

## Phase 4: User Story 2 - Bridge a category and see one conversation in two places (Priority: P1)

**Goal**: A bridge manager proposes a bridge between a local category and a partner category. After the partner's manager accepts, new topics, replies and first-post edits mirror in the chosen direction, attributed to their authors, with a "via" badge. The 30 most recent topics are copied on activation.

**Independent Test**: Link two sites, bridge a category two-way, post a topic on site A and reply to it on site B. Verify each post appears on the other side in the right order with the right author.

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T042 [P] [US2] Service spec `plugins/discourse-community-links/spec/services/community_links/bridge/propose_spec.rb`: default `Bridge.direction` is `two_way`; only users passing `can_manage_bridge?` may propose; a topic already mirrored on another bridge is refused (FR-007, FR-008, FR-012)
- [ ] T043 [P] [US2] Spec `plugins/discourse-community-links/spec/lib/community_links/payload/builder_spec.rb`: whispers, hidden posts, small-action posts and PMs never produce an item (FR-015); only `raw` is sent, never `cooked` (FR-019)
- [ ] T044 [P] [US2] Job spec `plugins/discourse-community-links/spec/jobs/community_links_apply_inbound_spec.rb`: items for one topic apply in sequence order; a reply whose parent is missing is parked and retried 10 times 30 seconds apart, then `Delivery.status` becomes `failed` (FR-020; data-model.md `Delivery.status`)
- [ ] T045 [P] [US2] System spec `plugins/discourse-community-links/spec/system/community_links/bridge_mirror_spec.rb` with a local partner fixture: a topic posted on one side appears on the other with the author and "via" badge; a reply lands in the same topic in order; a first-post edit appears on the other side (US2 AS3–AS5)
- [ ] T046 [P] [US2] QUnit test `plugins/discourse-community-links/test/javascripts/components/community-links-via-badge-test.js` for the "via [partner title]" badge text and escaping (FR-027)

### Implementation for User Story 2

- [ ] T047 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb` (`Service::Base`): creates `Bridge` with `Bridge.status` `proposed` and `Bridge.direction` (default `two_way`); creates the staff-only moderation group with no owners (FR-028); sends `bridges/propose`; logs "bridge proposed" (FR-044)
- [ ] T048 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_proposal.rb` (`Service::Base`): stores the inbound proposal as `Bridge.status` `proposed` with direction from the receiver's perspective; notifies the partner's bridge managers (FR-007, FR-009)
- [ ] T049 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` (`Service::Base`): on acceptance sets `Bridge.status` to `active` on both sides (FR-009); queues the backfill; logs "bridge accepted" (FR-044)
- [ ] T050 [US2] Create `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb` for propose and accept (authorised with `can_manage_bridge?`), and add the signed `bridges/propose` and `bridges/accept` endpoints to `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb` per contracts "Bridge management"
- [ ] T051 [US2] Create `plugins/discourse-community-links/lib/community_links/payload/builder.rb`: builds the item envelope (`delivery_id`, `item_type`, `bridge_ref`, `sequence`, `sent_at`, `author`, `topic`, `post`, `status`) from raw content; excludes whispers, hidden, small-action and PM content (FR-015); never includes partner-rendered HTML (FR-019)
- [ ] T052 [US2] Create `plugins/discourse-community-links/app/services/community_links/outbound/enqueue_item.rb` (`Service::Base`): assigns `Delivery.sequence` from a row-locked `Mirrored topic.next_sequence` (research D4); writes a `queued` `Delivery` with `Delivery.item_type`; enqueues `community_links_deliver` for the 30-second target
- [ ] T053 [US2] Create `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` registering post-created, post-edited and topic-created listeners through the plugin event API (verify exact event names in code, research D10); a listener enqueues only when the bridge is `active`, its direction includes sending, the topic is in the bridged tree, and the topic is not mirrored on another bridge (FR-012, FR-014); wire it from `plugins/discourse-community-links/plugin.rb`
- [ ] T054 [US2] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_create.rb` (`Service::Base`): creates the topic with `PostCreator` skipping the remote-author posting restrictions (trust level, rate limit, slow mode, approval queue, minimum length, new-user link limits; FR-017), cooks content locally from `raw` (FR-019), attributes the author via `ResolveAuthor`, and writes `Mirrored topic.origin` `remote` with `Mirrored topic.origin_topic_ref`
- [ ] T055 [US2] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_create.rb` (`Service::Base`) and `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_edit.rb` (`Service::Base`): replies via `PostCreator` and edits via `PostRevisor` with the same restriction skips and local cooking; `Mirrored post.origin` and `Mirrored post.origin_post_ref` recorded; parent-missing items return `parked` (FR-020)
- [ ] T056 [US2] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_expire_parked.rb`: parked deliveries past 10 attempts, 30 seconds apart, become `failed` (FR-020; data-model.md `Delivery.attempts`)
- [ ] T057 [US2] Create `plugins/discourse-community-links/app/services/community_links/outbound/backfill_bridge.rb` (`Service::Base`) and `plugins/discourse-community-links/app/jobs/regular/community_links_backfill.rb`: the 30 most recent topics by activity, open and closed, with full post history, sent in batches; `Bridge.backfill_count` 0 disables the copy (FR-013)
- [ ] T058 [US2] Register the `community_links_via` serializer attribute on posts from `plugins/discourse-community-links/plugin.rb` with `add_to_serializer` (partner title, FR-027), and create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-via-badge.gjs` rendering "via [partner title]" with escaped text
- [ ] T059 [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/category/community-links-bridge-panel.gjs` in the category edit surface: FormKit proposal form (link, partner category, direction defaulting to two-way), pending proposal accept action (FR-007, FR-008, FR-009); follow `discourse-admin-ui` and ui-kit primitives

**Checkpoint**: User Story 2 is functional. A two-way bridge mirrors topics, replies and first-post edits, and backfill runs on activation.

---

## Phase 5: User Story 3 - Moderation travels across the bridge (Priority: P2)

**Goal**: Closing, pinning, unlisting, deleting, recovering and moving mirrored topics take effect on the other side. Partner moderators moderate without a second account. Flags create review items on both sides and resolving one resolves the other.

**Independent Test**: On an active bridge, close a topic on site A and verify it is closed on site B. Have a partner moderator delete a post on site B and verify it is removed on site A.

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T060 [P] [US3] Service spec `plugins/discourse-community-links/spec/services/community_links/inbound/apply_moderation_spec.rb`: close, pin, unlist, archive, delete, recover mirror both ways; a move out of the tree keeps replies following the topic; a move back in mirrors it again (FR-014, FR-018, FR-030)
- [ ] T061 [P] [US3] Service spec `plugins/discourse-community-links/spec/services/community_links/identity/sync_moderator_status_spec.rb`: `moderator` true adds the author to the bridge's moderation group; a later false removes them on the next item (FR-029; spec Edge Cases)
- [ ] T062 [P] [US3] Service spec `plugins/discourse-community-links/spec/services/community_links/moderation/flag_spec.rb`: a flag on a mirrored post creates a `Reviewable` on each site; resolving on one side resolves the twin (FR-031)

### Implementation for User Story 3

- [ ] T063 [US3] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to enqueue `topic_status` items on status changes (closed, pinned, unlisted, archived; `Mirrored topic.origin` reflected in the item) (FR-014, FR-030)
- [ ] T064 [US3] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to enqueue `post_delete` and `post_recover` items from post destroy and recover events (FR-014, FR-030)
- [ ] T065 [US3] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to handle topic moves: moving out of the bridged tree sends `topic_move` with the destination category ref, and moving back in re-mirrors the topic; replies keep following the topic (FR-018; contracts "Rules")
- [ ] T066 [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_status.rb`, `apply_post_delete.rb`, `apply_post_recover.rb` and `apply_topic_move.rb` (all `Service::Base`), each applying the change through the core status and post services with the remote-author moderation actor (FR-030)
- [ ] T067 [US3] Create `plugins/discourse-community-links/app/services/community_links/identity/sync_moderator_status.rb` (`Service::Base`): adds or removes the author from the bridge's staff-only moderation group only, based on the item's `moderator` flag (FR-028, FR-029); remote authors are not added to any other local group (FR-017)
- [ ] T068 [US3] Create `plugins/discourse-community-links/app/services/community_links/moderation/create_mirrored_flag.rb` (`Service::Base`) for outbound `flag` items and inbound creation of a `Reviewable` on each side (FR-031)
- [ ] T069 [US3] Hook `Reviewable` resolution on a mirrored post into `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to enqueue `reviewable_resolved`, and create `plugins/discourse-community-links/app/services/community_links/inbound/apply_reviewable_resolved.rb` to resolve the twin (FR-031)

**Checkpoint**: User Story 3 is functional. Moderation and flag actions mirror in both directions.

---

## Phase 6: User Story 4 - One person, one identity (Priority: P2)

**Goal**: A person with the same primary email on both sites posts as their own local account. A partner author with no local match appears as a stable remote identity that cannot log in and holds no email.

**Independent Test**: Use one person with the same primary email on both sites and one person with no local account. Verify the first is attributed to their local account and the second gets a separate remote identity.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T070 [P] [US4] Request spec `plugins/discourse-community-links/spec/requests/community_links/remote_identity_login_spec.rb`: a remote identity cannot log in and has no `UserEmail` row (FR-023; research D8 verification step; `User` email validation skipped)
- [ ] T071 [P] [US4] Service spec `plugins/discourse-community-links/spec/services/community_links/identity/match_local_user_spec.rb`: matches only active, non-staged users by fingerprint; an inactive account yields no match and a remote identity instead (spec Edge Cases); the per-link lookup rate limit holds (research D13.2)
- [ ] T072 [P] [US4] Model spec `plugins/discourse-community-links/spec/models/community_links/email_fingerprint_spec.rb`: changing a user's primary email recomputes that user's fingerprint for each active link (FR-026); no raw email is stored

### Implementation for User Story 4

- [ ] T073 [US4] Create `plugins/discourse-community-links/app/services/community_links/identity/match_local_user.rb` (`Service::Base`): looks up `Email fingerprint.fingerprint` for the link, restricted to active non-staged users; applies a per-link cap on lookups per hour (research D13.2); no email is exchanged (FR-025)
- [ ] T074 [US4] Update `plugins/discourse-community-links/app/services/community_links/identity/resolve_author.rb` to try `MatchLocalUser` first and fall back to the remote identity when there is no match (FR-025; US4 AS1–AS2)
- [ ] T075 [US4] Add `add_model_callback(UserEmail, :after_save)` in `plugins/discourse-community-links/plugin.rb` and create `plugins/discourse-community-links/app/services/community_links/identity/refresh_fingerprints.rb` (`Service::Base`) to recompute `Email fingerprint.fingerprint` when `primary` changes (FR-026)
- [ ] T076 [US4] Create `plugins/discourse-community-links/app/jobs/regular/community_links_fingerprint_backfill.rb` to compute fingerprints for existing users when a link becomes `active` (research D8; data-model.md `Email fingerprint.fingerprint`)

**Checkpoint**: User Story 4 is functional. Matched and remote authors attribute correctly and remote identities cannot log in.

---

## Phase 7: User Story 5 - Unlinking stops everything immediately (Priority: P2)

**Goal**: Removing a link stops all bridges in both directions at once. Mirrored topics stay readable with the end-date notice. The partner is told and shows the same notice. Inbound items queued before removal are accepted for 72 hours.

**Independent Test**: Remove a link while a bridge is active. Verify new posts on either side stop crossing, mirrored topics remain with the notice, and the other site shows the same notice.

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T077 [P] [US5] Service spec `plugins/discourse-community-links/spec/services/community_links/link/remove_spec.rb`: removal stops all bridges both ways; queued outbound items are cancelled except the removal notice; `Mirrored topic.removed_notice_at` is set; fingerprint rows are deleted; "link removed" is logged (FR-038, FR-044)
- [ ] T078 [P] [US5] Request spec `plugins/discourse-community-links/spec/requests/community_links/inbound_removal_spec.rb`: the partner's removal notice stops outbound and shows the notice (FR-039); an item with `sent_at` before `Link.removed_at` is accepted within 72 hours and refused after (FR-040; data-model.md `Link.removed_at`)

### Implementation for User Story 5

- [ ] T079 [US5] Create `plugins/discourse-community-links/app/services/community_links/link/remove.rb` (`Service::Base`): sets `Link.status` `removed` and `Link.removed_at`; stops every bridge in both directions; sets `Mirrored topic.removed_notice_at` on mirrored topics; cancels queued outbound deliveries except the notice; deletes `Email fingerprint` rows; sends the signed `links/remove` notice; logs "link removed" (FR-038, FR-039, FR-044)
- [ ] T080 [US5] Extend `plugins/discourse-community-links/app/services/community_links/inbound/receive_item.rb` to accept an item on a removed link only when its `sent_at` is before `Link.removed_at` and it is received within 72 hours of `Link.removed_at`; otherwise refuse with `403` (FR-040; contracts "Errors")
- [ ] T081 [US5] Handle the inbound `links/remove` notice in `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb` to stop outbound for all bridges and set the notice on mirrored topics (FR-039)
- [ ] T082 [US5] Add `add_to_serializer(:topic, :community_links_notice)` in `plugins/discourse-community-links/plugin.rb` and create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-removed-notice.gjs` showing "This conversation was shared with [partner] until [date]" (FR-038); if the topic model declares a `Fields` interface, update it and its type test in the same change (CLAUDE.md "Model types follow the server")

**Checkpoint**: User Story 5 is functional. Unlinking stops traffic at once and leaves a clear notice on both sides.

---

## Phase 8: User Story 6 - Mirrored posts keep their images and attachments (Priority: P2)

**Goal**: Images and attachments in mirrored posts are copied to the receiving site through a URL policy that allows only the partner's base address and announced upload hosts. A failed upload leaves the original link and records the error.

**Independent Test**: Post a topic with an image on site A. Make site A's storage unreachable from site B after mirroring and verify the image still displays on site B.

### Tests for User Story 6 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T083 [P] [US6] Spec `plugins/discourse-community-links/spec/lib/community_links/media/url_policy_spec.rb`: only the partner base address and announced upload hosts are allowed; plain HTTP only where `Upload host.scheme_allowed_http` is true (FR-033; data-model.md `Upload host.scheme_allowed_http`)
- [ ] T084 [P] [US6] Service spec `plugins/discourse-community-links/spec/services/community_links/media/fetch_and_store_spec.rb`: at most 3 redirects, each hop re-validated; size cap from `community_links_upload_max_mb`; 30-second read timeout; failure keeps the original link and sets `Delivery.last_error` (FR-032, FR-034, FR-035)
- [ ] T085 [P] [US6] Job spec `plugins/discourse-community-links/spec/jobs/community_links_refresh_manifests_spec.rb`: daily refresh updates `Upload host.host` rows so a move to a new announced host needs no re-link (FR-037; data-model.md `Upload host.host`)

### Implementation for User Story 6

- [ ] T086 [US6] Create `plugins/discourse-community-links/lib/community_links/media/url_policy.rb`: allowlist of the link's `Link.partner_base_url` and its `Upload host.host` rows; HTTP only for hosts with `Upload host.scheme_allowed_http`; checked before any request is built (FR-033)
- [ ] T087 [US6] Create `plugins/discourse-community-links/app/services/community_links/media/fetch_and_store.rb` (`Service::Base`): fetches through `FinalDestination` with `allowed_private_hosts` set to the link's hosts (FR-036); redirects capped at 3 and re-validated; size cap from `community_links_upload_max_mb` (max 100); 30-second read timeout; stores via `UploadCreator`; on failure records `Delivery.last_error` and leaves the original link (FR-035)
- [ ] T088 [US6] Create `plugins/discourse-community-links/app/jobs/regular/community_links_import_upload.rb` to import one partner file and rewrite the mirrored post's `raw` to the local upload before re-cooking (FR-032); enqueue it from `apply_post_create.rb` and `apply_post_edit.rb` for each `post.uploads` entry
- [ ] T089 [US6] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` so that when a mirrored post whose upload was imported is edited, the local copy is sent back in the next outbound update (spec Edge Cases)
- [ ] T090 [US6] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_manifests.rb`: daily refresh of `Upload host` rows and `Link.manifest_refreshed_at` from the partner's announcement (FR-037)

**Checkpoint**: User Story 6 is functional. Mirrored images are stored locally and the SSRF policy is enforced.

---

## Phase 9: User Story 7 - Pause, remove and grow a bridge (Priority: P3)

**Goal**: Bridge managers pause and resume a bridge (held items are delivered in order, up to 7 days), remove a bridge (mirrored topics stay read-only), and new subcategories are created on the partner side on first use.

**Independent Test**: Pause a bridge, post on site A, verify nothing arrives on site B; resume and verify the queued posts arrive. Create a subcategory under the bridged category on site A and verify it appears under the mirrored category on site B.

### Tests for User Story 7 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T091 [P] [US7] Service spec `plugins/discourse-community-links/spec/services/community_links/bridge/pause_resume_spec.rb`: a paused `Bridge.status` holds outbound items as `Delivery.status` `held` for up to 7 days; resume releases them in original order (FR-011)
- [ ] T092 [P] [US7] Service spec `plugins/discourse-community-links/spec/services/community_links/bridge/remove_spec.rb`: removing a bridge sets `Bridge.status` `removed` and stops mirroring; mirrored topics remain read-only; a partner `410` marks the sender's bridge removed (FR-011, FR-022)
- [ ] T093 [P] [US7] System spec `plugins/discourse-community-links/spec/system/community_links/subcategory_growth_spec.rb`: a subcategory created under the bridged category appears under the mirrored category on the partner side, created on first use (FR-010)

### Implementation for User Story 7

- [ ] T094 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb` (`Service::Base`): sets `Bridge.status` `paused` and `Bridge.paused_at`; moves outbound items to `held`; sends the signed pause notice; logs "bridge paused" (FR-011, FR-044)
- [ ] T095 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/resume.rb` (`Service::Base`): sets `Bridge.status` back to `active` and releases `held` deliveries in their original `Delivery.sequence` order (FR-011)
- [ ] T096 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb` (`Service::Base`): sets `Bridge.status` `removed` and `Bridge.removed_at`; stops mirroring; sends the signed removal notice; logs "bridge removed" (FR-011, FR-044)
- [ ] T097 [US7] Extend `plugins/discourse-community-links/app/jobs/scheduled/community_links_retry_deliveries.rb` to mark `held` deliveries older than 7 days as `failed` (FR-011; data-model.md `Delivery.status`)
- [ ] T098 [US7] Add the signed pause, resume and remove endpoints to `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb`, and make items for a removed bridge return `410` (contracts "Bridge management", FR-022)
- [ ] T099 [US7] Create `plugins/discourse-community-links/lib/community_links/mirror/subcategory_listener.rb` (category-created event) enqueuing the new subcategory, and extend `apply_topic_create.rb` to create the partner-side subcategory on first use (FR-010)
- [ ] T100 [US7] Extend `plugins/discourse-community-links/assets/javascripts/discourse/components/category/community-links-bridge-panel.gjs` with pause, resume and remove controls, with confirmation for remove

**Checkpoint**: User Story 7 is functional. Bridges can be paused, resumed, removed, and grow with subcategories.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Activity reporting, retention, contract reconciliation, security review and validation

- [ ] T101 Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_purge_records.rb`: deletes `Delivery` rows and dedupe records older than 30 days (FR-021; data-model.md `Delivery` created-at index)
- [ ] T102 Create `plugins/discourse-community-links/app/controllers/community_links/admin/activity_controller.rb` and `plugins/discourse-community-links/app/services/community_links/admin/link_activity.rb` (`Service::Base`): per-link deliveries in and out per day, failures with `Delivery.last_error`, median latency from `Delivery.first_attempt_at` and `Delivery.completed_at` (FR-035, FR-045)
- [ ] T103 [P] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-activity.gjs` with `d-table` and empty states for the link activity page (FR-045)
- [ ] T104 [P] Add a request spec `plugins/discourse-community-links/spec/requests/community_links/staff_action_log_spec.rb` confirming all six FR-044 actions are logged: link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, removed
- [ ] T105 Reconcile the RECONCILE items in `specs/001-community-links/contracts/partner-link-api.md` (header names and signing string, fingerprint input and key, manifest fields, reference formats, flag identity) with PRD §7 once it is available; the PRD is not in this repository, so this stays open until the owner supplies it
- [ ] T106 Security review of `plugins/discourse-community-links/` and `lib/final_destination.rb` against CLAUDE.md Security: no `verify: false`; TLS and timeout options passed to `Net::HTTP.start`; every outbound URL validated through `FinalDestination` on each hop; no partner `cooked` stored or rendered; no email in payloads or logs (run the security-review skill on the pending branch)
- [ ] T107 Run the automated checks from quickstart.md: `bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test`, and `bin/lint --fix --recent` once implementation is complete
- [ ] T108 Run quickstart.md scenarios 1–10 (`specs/001-community-links/quickstart.md`) on two development sites (Site A and Site B) and record the results in `specs/001-community-links/quickstart.md` notes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phase 3+)**: All depend on Foundational. US1 must complete first because it creates links. US2 depends on US1 (needs an active link). US3–US7 depend on US2 (need mirroring) except where noted below.
- **Polish (Final Phase)**: Depends on the stories being complete

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Creates the link lifecycle.
- **US2 (P1)**: Needs an active link from US1. Core mirroring.
- **US3 (P2)**: Needs mirroring from US2.
- **US4 (P2)**: Needs `ResolveAuthor` from Foundational; matching is independent of US3 and can run in parallel with it.
- **US5 (P2)**: Needs US1 (links) and US2 (bridges and mirrored topics).
- **US6 (P2)**: Needs US2 (mirrored posts); independent of US3–US5.
- **US7 (P3)**: Needs US2 (bridges) and the retry poller from Foundational.

### Within Each User Story

- Tests written first and failing before implementation
- Models before services; services before controllers and jobs; backend before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002–T005 in parallel
- Foundational: migrations T009–T010; models T012–T015; helpers T017–T020; T007 alongside T006 once the allowance is designed
- Within each story: the test tasks marked [P] together; UI components marked [P]
- US4 and US6 can run in parallel with US3 after US2 completes

---

## Notes on Open Decisions (recorded for implementers)

- **FR-017 versus FR-029 (decision)**: FR-017 says remote authors never join local groups. FR-029 requires membership of the bridge's own moderation group to follow the partner's moderator flag. Decision: the bridge-owned moderation group is the only group a remote author may join (T067 restricts `SyncModeratorStatus` to it). Confirm with the PM before beta.
- **Unlink versus in-flight items (decision)**: FR-040 window is kept per the spec Assumptions. Confirm with the PM before beta.
- **Fingerprint and private-network reviews (not tasks)**: the hosting and infrastructure reviewer must sign off on D6 (T006, T087) and the email matching risk (T073) before beta.
- **Match rate limit (decision)**: the per-link lookup cap in T073 is set in code, with its value chosen during implementation and recorded in research.md D13.2.

---

## Implementation Strategy

### MVP First (User Story 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (critical; blocks all stories)
3. Complete Phase 3: US1 (link two sites)
4. Complete Phase 4: US2 (bridge and mirror)
5. **STOP and VALIDATE**: run quickstart scenarios 1 and 2

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 → MVP (two P1 stories)
3. US3 + US4 + US5 + US6 → P2 hardening, moderation, identity, unlink, media
4. US7 → P3 management features
5. Polish → activity page, retention, reconciliation, security, validation

---

## Summary

- Total tasks: 108
- Setup: 5 (T001–T005); Foundational: 21 (T006–T026); US1: 15 (T027–T041); US2: 18 (T042–T059); US3: 10 (T060–T069); US4: 7 (T070–T076); US5: 6 (T077–T082); US6: 8 (T083–T090); US7: 10 (T091–T100); Polish: 8 (T101–T108)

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

- [X] T001 Create plugin skeleton `plugins/discourse-community-links/about.json` and `plugins/discourse-community-links/plugin.rb` with `enabled_site_setting :community_links_enabled` and requires for `lib/community_links/`; wiring only, per plan.md Source Code
- [X] T002 [P] Define settings in `plugins/discourse-community-links/config/settings.yml`: `community_links_enabled` (default false, validator requires `enable_category_group_moderation`, FR-041/FR-042), `community_links_max_links` (default 10, FR-001), `community_links_upload_max_mb` (default 25, max 100, FR-032), `community_links_backfill_count` (default 30, 0 disables, FR-013); follow `.skills/discourse-site-settings`
- [X] T003 [P] Create locale scaffolding `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with sentence-case keys and placeholders for partner title and end date (no split strings)
- [X] T004 [P] Create `plugins/discourse-community-links/assets/stylesheets/community-links.scss` using BEM `community-links-*` naming and register it with `register_asset` in `plugins/discourse-community-links/plugin.rb`
- [X] T005 [P] Create `plugins/discourse-community-links/config/routes.rb` with two scopes: admin JSON under `/community-links/` and signed site-to-site API under `/community-links/` (paths per contracts/partner-link-api.md), and mount it from `plugins/discourse-community-links/plugin.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, signing, outbound/inbound transport and identity primitives that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Core change (only one allowed, research D6)

- [X] T006 Add an opt-in per-call allowance `allowed_private_hosts:` to `lib/final_destination.rb` that permits private addresses only for the hostnames listed in that call, re-checked on every redirect hop; no site setting, default behaviour unchanged (FR-034, FR-036); do not change `lib/final_destination/ssrf_detector.rb` behaviour for other addresses
- [X] T007 [P] Extend `spec/lib/final_destination_spec.rb` with allowance tests: listed private host connects, unlisted private address refused, redirect to unlisted private address refused, and existing behaviour unchanged (research D6 verification step)

### Schema (`.skills/discourse-migration`)

- [X] T008 Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_links.rb` for `community_links_links`, `community_links_upload_hosts` and `community_links_invitations` with the columns and indexes in data-model.md (Link, Upload host, Invitation)
- [X] T009 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_bridges.rb` for `community_links_bridges`, `community_links_mirrored_topics` and `community_links_mirrored_posts` with the unique indexes in data-model.md (Bridge, Mirrored topic, Mirrored post)
- [X] T010 [P] Create migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_identities_and_deliveries.rb` for `community_links_remote_identities`, `community_links_email_fingerprints` and `community_links_deliveries`, including unique (`link_id`, `direction`, `delivery_id`) and `created_at` index for the 30-day purge (data-model.md Remote identity, Email fingerprint, Delivery)

### Models (`app/models/community_links/`)

- [X] T011 Create `plugins/discourse-community-links/app/models/community_links/link.rb`: `Link.status` (`pending`, `active`, `removed`); `Link.handle` generated once, 2–8 lowercase alphanumerics, unique per site; `Link.secret_current`, `Link.secret_previous` and `Link.fingerprint_key` encrypted with `ActiveSupport::MessageEncryptor`; associations to bridges, upload hosts and deliveries (data-model.md `Link.handle`, `Link.status`, `Link.secret_current`, `Link.partner_base_url`)
- [X] T012 [P] Create `plugins/discourse-community-links/app/models/community_links/upload_host.rb` (data-model.md `Upload host.host`, `Upload host.scheme_allowed_http`; unique per link) and `plugins/discourse-community-links/app/models/community_links/invitation.rb` (data-model.md `Invitation.code_digest`, `Invitation.expires_at`, `Invitation.status`; raw code never stored)
- [X] T013 [P] Create `plugins/discourse-community-links/app/models/community_links/bridge.rb` with `Bridge.direction` (`two_way` default, `receive_only`, `send_only`), `Bridge.status` (`proposed`, `active`, `paused`, `removed`), `Bridge.backfill_count` default 30, and the one-non-removed-bridge-per-link-and-category rule (data-model.md Bridge)
- [X] T014 [P] Create `plugins/discourse-community-links/app/models/community_links/mirrored_topic.rb` (`Mirrored topic.origin`, `Mirrored topic.origin_topic_ref`, `Mirrored topic.next_sequence`, `Mirrored topic.removed_notice_at`, unique `topic_id`) and `plugins/discourse-community-links/app/models/community_links/mirrored_post.rb` (`Mirrored post.origin`, `Mirrored post.origin_post_ref`)
- [X] T015 [P] Create `plugins/discourse-community-links/app/models/community_links/remote_identity.rb` (`Remote identity.partner_user_ref`, unique per link), `plugins/discourse-community-links/app/models/community_links/email_fingerprint.rb` (`Email fingerprint.fingerprint`, unique per link and user) and `plugins/discourse-community-links/app/models/community_links/delivery.rb` (`Delivery.item_type` and `Delivery.status` enums, `Delivery.delivery_id`, `Delivery.attempts`, `Delivery.next_attempt_at`)

### Protocol helpers (`lib/community_links/`)

- [X] T016 Create `plugins/discourse-community-links/lib/community_links/signing.rb`: `HMAC-SHA256` over `timestamp.nonce.raw_body` as hex, constant-time comparison, ±5 minute skew, accepts the previous secret only while `Link.secret_previous_expires_at` is in the future (data-model.md `Link.secret_previous_expires_at`; FR-005; contracts "Signature")
- [X] T017 [P] Create `plugins/discourse-community-links/lib/community_links/fingerprint.rb`: `HMAC-SHA256(Link.fingerprint_key, lowercased primary email)`; the raw email is never persisted, logged or sent (FR-025; data-model.md `Email fingerprint.fingerprint`)
- [X] T018 [P] Create `plugins/discourse-community-links/lib/community_links/manifest.rb` to build and parse this site's manifest (`partner_site_id`, `title`, `logo_url`, `base_url`, `upload_hosts` with `allow_http`, `protocol_version`, `generated_at`) per contracts/partner-link-api.md
- [X] T019 [P] Create `plugins/discourse-community-links/lib/community_links/backoff.rb`: delay `min(60 s × 2^(attempts-1), 6 h)` and the 7-day give-up point measured from first attempt (research D3; FR-022; data-model.md `Delivery.attempts`)
- [X] T020 [P] Create `plugins/discourse-community-links/lib/community_links/guardian_extension.rb` with `can_manage_community_links?` (site admins only, FR-006) and `can_manage_bridge?(category)` (category moderators and admins, FR-007); register it from `plugins/discourse-community-links/plugin.rb`

### Transport

- [X] T021 Create `plugins/discourse-community-links/app/services/community_links/outbound/send_delivery.rb` (`Service::Base`): signed POST through `FinalDestination` with `allowed_private_hosts` set to the link's announced hosts (FR-036); maps responses per contracts "Response to unreachable sender requests" (2xx and 202 → `sent`; 410 → bridge `removed`; 401/403 → `failed`; network, 429, 5xx → retry); refuses to send when `Link.status` is `removed` (FR-038); records `Delivery.last_error`
- [X] T022 [P] Create `plugins/discourse-community-links/app/jobs/regular/community_links_deliver.rb` (send one delivery now, 30 s target) and `plugins/discourse-community-links/app/jobs/scheduled/community_links_retry_deliveries.rb` (per-minute poller for due `Delivery.next_attempt_at`; marks `Delivery.status` `failed` after 7 days, FR-022)
- [X] T023 Create `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb` for item intake: no session and no CSRF filter; signature verified by `lib/community_links/signing.rb`; `401`, `403`, `404`, `413`, `422` and `429` per contracts "Errors"; skips session and CSRF filters only for this controller
- [X] T024 Create `plugins/discourse-community-links/app/services/community_links/inbound/receive_item.rb` (`Service::Base`): dedupes on (`link_id`, `direction`, `delivery_id`) and answers `duplicate` for a repeat (FR-021; data-model.md `Delivery.status`); stores a `received` `Delivery`; enqueues the apply job; answers `queued`
- [X] T025 Create `plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb`: takes `DistributedMutex` keyed by link and origin topic ref (research D4); dispatches on `Delivery.item_type` to `app/services/community_links/inbound/apply_*.rb` handlers added by each story

### Identity primitive

- [X] T026 Create `plugins/discourse-community-links/app/services/community_links/identity/resolve_author.rb` (`Service::Base`): get-or-create the remote identity per (link, `Remote identity.partner_user_ref`) as a staged user with username `<partner-username>.<Link.handle>`, no `UserEmail` row, partner display name and avatar refreshed from each item, and profile note "Member of [partner title]" linking `partner_profile_url` (FR-023, FR-024; data-model.md Remote identity, `Link.handle`). Matching by fingerprint is added in US4.

**Checkpoint**: Foundation ready. Signing, transport, dedupe, and the remote identity primitive exist. User story work can begin.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: A site administrator invites a partner, the partner's administrator enters the one-time code, sees the partner's title, logo and base address, confirms, and both sides hold an active link. The secret can be rotated, and only administrators can do these actions.

**Independent Test**: With two test sites, create an invitation on site A, accept it on site B, confirm, and verify both sites show the link as active with the partner's title and base address.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T027 [P] [US1] Request spec `plugins/discourse-community-links/spec/requests/community_links/admin/links_controller_spec.rb`: non-admins refused for invite, accept, remove and rotate (FR-006, US1 AS5); invitation creation refused at `community_links_max_links` (FR-001)
- [X] T028 [P] [US1] Service spec `plugins/discourse-community-links/spec/services/community_links/link/invite_spec.rb`: only `Invitation.code_digest` stored, code shown once, `Invitation.expires_at` is 7 days out, `Invitation.status` `open` (FR-002)
- [X] T029 [P] [US1] Request spec `plugins/discourse-community-links/spec/requests/community_links/inbound_handshake_spec.rb`: a used or expired code is refused and creates no link (US1 AS4); confirm makes both sides `active`; rotate keeps the previous secret until `Link.secret_previous_expires_at` (FR-005)
- [X] T030 [P] [US1] QUnit test `plugins/discourse-community-links/test/javascripts/components/admin/community-links-accept-form-test.js`: partner title, logo and base address are shown and nothing is stored before explicit confirm (FR-003)

### Implementation for User Story 1

- [X] T031 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/invite.rb` (`Service::Base`): enforces `community_links_max_links` over non-removed links (FR-001); generates a code of at least 32 characters; stores `Invitation.code_digest`; sets `Invitation.expires_at` to 7 days out; logs "link invited" with `StaffActionLogger` (FR-044)
- [X] T032 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/accept_code.rb` (`Service::Base`): finds the digest with `Invitation.status` `open` and unexpired; fetches the inviter's manifest through the outbound client; returns title, logo and base address for confirmation without storing a `Link` (FR-003)
- [X] T033 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/confirm.rb` (`Service::Base`): on explicit confirmation stores the `Link` with encrypted `Link.secret_current` and `Link.fingerprint_key`, sets `Link.status` to `active` once the partner confirms, marks the invitation used (`Invitation.status` `used`, `Invitation.used_at`), logs "link accepted", and sends the signed `links/confirm` request (FR-002, FR-003)
- [X] T034 [US1] Create `plugins/discourse-community-links/app/services/community_links/link/rotate_secret.rb` (`Service::Base`): new `Link.secret_current`; previous secret kept with `Link.secret_previous_expires_at` 24 hours out (FR-005); sends the signed `links/rotate` notice; logs "secret rotated" (FR-044)
- [X] T035 [US1] Create `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`: index, create invitation, accept preview, confirm, rotate and remove (remove is guarded here; behaviour is in US5); authorise with `can_manage_community_links?` (FR-006); status codes per CLAUDE.md HTTP Response Codes (`201` with the code on create)
- [X] T036 [US1] Create `plugins/discourse-community-links/app/serializers/community_links/link_serializer.rb` with partner title, base address, `Link.status`, bridge count, and `Link.last_delivered_in_at` and `Link.last_delivered_out_at` (FR-004)
- [X] T037 [US1] Add the signed handshake endpoints to `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb`: public rate-limited `GET manifest`, `POST invitations/accept`, `POST links/confirm`, `POST links/rotate`, and `POST links/remove` (signature-verified; removal behaviour in US5) per contracts "Link handshake"
- [X] T038 [US1] Create the admin route and template under `plugins/discourse-community-links/assets/javascripts/discourse/routes/` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/` following `discourse-admin-ui` (`DPageHeader`, `AdminConfigAreaCard`, empty state)
- [X] T039 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-link-list.gjs`: partner title, base address, status, bridge count, last delivery in and out per link, in a `d-table` with an empty state (FR-004)
- [X] T040 [P] [US1] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-invite-form.gjs` with FormKit (partner base address, display name); shows the code once and not again on reload (FR-002)
- [X] T041 [US1] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-accept-form.gjs` with FormKit: code entry, then partner title, logo and base address with an explicit confirm button before anything is stored (FR-003)

**Checkpoint**: User Story 1 is functional. Two sites can link, confirm, rotate and show link status.

---

## Phase 4: User Story 2 - Bridge a category and see one conversation in two places (Priority: P1)

**Goal**: A bridge manager proposes a bridge between a local category and a partner category. After the partner's manager accepts, new topics, replies and first-post edits mirror in the chosen direction, attributed to their authors, with a "via" badge. The 30 most recent topics are copied on activation.

**Independent Test**: Link two sites, bridge a category two-way, post a topic on site A and reply to it on site B. Verify each post appears on the other side in the right order with the right author.

### Tests for User Story 2 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T042 [P] [US2] Service spec `plugins/discourse-community-links/spec/services/community_links/bridge/propose_spec.rb`: default `Bridge.direction` is `two_way`; only users passing `can_manage_bridge?` may propose; a topic already mirrored on another bridge is refused (FR-007, FR-008, FR-012)
- [X] T043 [P] [US2] Spec `plugins/discourse-community-links/spec/lib/community_links/payload/builder_spec.rb`: whispers, hidden posts, small-action posts and PMs never produce an item (FR-015); only `raw` is sent, never `cooked` (FR-019)
- [X] T044 [P] [US2] Job spec `plugins/discourse-community-links/spec/jobs/community_links_apply_inbound_spec.rb`: items for one topic apply in sequence order; a reply whose parent is missing is parked and retried 10 times 30 seconds apart, then `Delivery.status` becomes `failed` (FR-020; data-model.md `Delivery.status`)
- [X] T045 [P] [US2] System spec `plugins/discourse-community-links/spec/system/community_links/bridge_mirror_spec.rb` with a local partner fixture: a topic posted on one side appears on the other with the author and "via" badge; a reply lands in the same topic in order; a first-post edit appears on the other side (US2 AS3–AS5)
- [X] T046 [P] [US2] QUnit test `plugins/discourse-community-links/test/javascripts/components/community-links-via-badge-test.js` for the "via [partner title]" badge text and escaping (FR-027)

### Implementation for User Story 2

- [X] T047 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb` (`Service::Base`): creates `Bridge` with `Bridge.status` `proposed` and `Bridge.direction` (default `two_way`); creates the staff-only moderation group with no owners (FR-028); sends `bridges/propose`; logs "bridge proposed" (FR-044)
- [X] T048 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/receive_proposal.rb` (`Service::Base`): stores the inbound proposal as `Bridge.status` `proposed` with direction from the receiver's perspective; notifies the partner's bridge managers (FR-007, FR-009)
- [X] T049 [US2] Create `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` (`Service::Base`): on acceptance sets `Bridge.status` to `active` on both sides (FR-009); queues the backfill; logs "bridge accepted" (FR-044)
- [X] T050 [US2] Create `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb` for propose and accept (authorised with `can_manage_bridge?`), and add the signed `bridges/propose` and `bridges/accept` endpoints to `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb` per contracts "Bridge management"
- [X] T051 [US2] Create `plugins/discourse-community-links/lib/community_links/payload/builder.rb`: builds the item envelope (`delivery_id`, `item_type`, `bridge_ref`, `sequence`, `sent_at`, `author`, `topic`, `post`, `status`) from raw content; excludes whispers, hidden, small-action and PM content (FR-015); never includes partner-rendered HTML (FR-019)
- [X] T052 [US2] Create `plugins/discourse-community-links/app/services/community_links/outbound/enqueue_item.rb` (`Service::Base`): assigns `Delivery.sequence` from a row-locked `Mirrored topic.next_sequence` (research D4); writes a `queued` `Delivery` with `Delivery.item_type`; enqueues `community_links_deliver` for the 30-second target
- [X] T053 [US2] Create `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` registering post-created, post-edited and topic-created listeners through the plugin event API (verify exact event names in code, research D10); a listener enqueues only when the bridge is `active`, its direction includes sending, the topic is in the bridged tree, and the topic is not mirrored on another bridge (FR-012, FR-014); wire it from `plugins/discourse-community-links/plugin.rb`
- [X] T054 [US2] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_create.rb` (`Service::Base`): creates the topic with `PostCreator` skipping the remote-author posting restrictions (trust level, rate limit, slow mode, approval queue, minimum length, new-user link limits; FR-017), cooks content locally from `raw` (FR-019), attributes the author via `ResolveAuthor`, and writes `Mirrored topic.origin` `remote` with `Mirrored topic.origin_topic_ref`
- [X] T055 [US2] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_create.rb` (`Service::Base`) and `plugins/discourse-community-links/app/services/community_links/inbound/apply_post_edit.rb` (`Service::Base`): replies via `PostCreator` and edits via `PostRevisor` with the same restriction skips and local cooking; `Mirrored post.origin` and `Mirrored post.origin_post_ref` recorded; parent-missing items return `parked` (FR-020)
- [X] T056 [US2] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_expire_parked.rb`: parked deliveries past 10 attempts, 30 seconds apart, become `failed` (FR-020; data-model.md `Delivery.attempts`)
- [X] T057 [US2] Create `plugins/discourse-community-links/app/services/community_links/outbound/backfill_bridge.rb` (`Service::Base`) and `plugins/discourse-community-links/app/jobs/regular/community_links_backfill.rb`: the 30 most recent topics by activity, open and closed, with full post history, sent in batches; `Bridge.backfill_count` 0 disables the copy (FR-013)
- [X] T058 [US2] Register the `community_links_via` serializer attribute on posts from `plugins/discourse-community-links/plugin.rb` with `add_to_serializer` (partner title, FR-027), and create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-via-badge.gjs` rendering "via [partner title]" with escaped text
- [X] T059 [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/category/community-links-bridge-panel.gjs` in the category edit surface: FormKit proposal form (link, partner category, direction defaulting to two-way), pending proposal accept action (FR-007, FR-008, FR-009); follow `discourse-admin-ui` and ui-kit primitives

**Checkpoint**: User Story 2 is functional. A two-way bridge mirrors topics, replies and first-post edits, and backfill runs on activation.

---

## Phase 5: User Story 3 - Moderation travels across the bridge (Priority: P2)

**Goal**: Closing, pinning, unlisting, deleting, recovering and moving mirrored topics take effect on the other side. Partner moderators moderate without a second account. Flags create review items on both sides and resolving one resolves the other.

**Independent Test**: On an active bridge, close a topic on site A and verify it is closed on site B. Have a partner moderator delete a post on site B and verify it is removed on site A.

### Tests for User Story 3 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T060 [P] [US3] Service spec `plugins/discourse-community-links/spec/services/community_links/inbound/apply_moderation_spec.rb`: close, pin, unlist, archive, delete, recover mirror both ways; a move out of the tree keeps replies following the topic; a move back in mirrors it again (FR-014, FR-018, FR-030)
- [X] T061 [P] [US3] Service spec `plugins/discourse-community-links/spec/services/community_links/identity/sync_moderator_status_spec.rb`: `moderator` true adds the author to the bridge's moderation group; a later false removes them on the next item (FR-029; spec Edge Cases)
- [X] T062 [P] [US3] Service spec `plugins/discourse-community-links/spec/services/community_links/moderation/flag_spec.rb`: a flag on a mirrored post creates a `Reviewable` on each site; resolving on one side resolves the twin (FR-031)

### Implementation for User Story 3

- [X] T063 [US3] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to enqueue `topic_status` items on status changes (closed, pinned, unlisted, archived; `Mirrored topic.origin` reflected in the item) (FR-014, FR-030)
- [X] T064 [US3] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to enqueue `post_delete` and `post_recover` items from post destroy and recover events (FR-014, FR-030)
- [X] T065 [US3] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to handle topic moves: moving out of the bridged tree sends `topic_move` with the destination category ref, and moving back in re-mirrors the topic; replies keep following the topic (FR-018; contracts "Rules")
- [X] T066 [US3] Create `plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_status.rb`, `apply_post_delete.rb`, `apply_post_recover.rb` and `apply_topic_move.rb` (all `Service::Base`), each applying the change through the core status and post services with the remote-author moderation actor (FR-030)
- [X] T067 [US3] Create `plugins/discourse-community-links/app/services/community_links/identity/sync_moderator_status.rb` (`Service::Base`): adds or removes the author from the bridge's staff-only moderation group only, based on the item's `moderator` flag (FR-028, FR-029); remote authors are not added to any other local group (FR-017)
- [X] T068 [US3] Create `plugins/discourse-community-links/app/services/community_links/moderation/create_mirrored_flag.rb` (`Service::Base`) for outbound `flag` items and inbound creation of a `Reviewable` on each side (FR-031)
- [X] T069 [US3] Hook `Reviewable` resolution on a mirrored post into `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` to enqueue `reviewable_resolved`, and create `plugins/discourse-community-links/app/services/community_links/inbound/apply_reviewable_resolved.rb` to resolve the twin (FR-031)

**Checkpoint**: User Story 3 is functional. Moderation and flag actions mirror in both directions.

---

## Phase 6: User Story 4 - One person, one identity (Priority: P2)

**Goal**: A person with the same primary email on both sites posts as their own local account. A partner author with no local match appears as a stable remote identity that cannot log in and holds no email.

**Independent Test**: Use one person with the same primary email on both sites and one person with no local account. Verify the first is attributed to their local account and the second gets a separate remote identity.

### Tests for User Story 4 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T070 [P] [US4] Request spec `plugins/discourse-community-links/spec/requests/community_links/remote_identity_login_spec.rb`: a remote identity cannot log in and has no `UserEmail` row (FR-023; research D8 verification step; `User` email validation skipped)
- [X] T071 [P] [US4] Service spec `plugins/discourse-community-links/spec/services/community_links/identity/match_local_user_spec.rb`: matches only active, non-staged users by fingerprint; an inactive account yields no match and a remote identity instead (spec Edge Cases); the per-link lookup rate limit holds (research D13.2)
- [X] T072 [P] [US4] Model spec `plugins/discourse-community-links/spec/models/community_links/email_fingerprint_spec.rb`: changing a user's primary email recomputes that user's fingerprint for each active link (FR-026); no raw email is stored

### Implementation for User Story 4

- [X] T073 [US4] Create `plugins/discourse-community-links/app/services/community_links/identity/match_local_user.rb` (`Service::Base`): looks up `Email fingerprint.fingerprint` for the link, restricted to active non-staged users; applies a per-link cap on lookups per hour (research D13.2); no email is exchanged (FR-025)
- [X] T074 [US4] Update `plugins/discourse-community-links/app/services/community_links/identity/resolve_author.rb` to try `MatchLocalUser` first and fall back to the remote identity when there is no match (FR-025; US4 AS1–AS2)
- [X] T075 [US4] Add `add_model_callback(UserEmail, :after_save)` in `plugins/discourse-community-links/plugin.rb` and create `plugins/discourse-community-links/app/services/community_links/identity/refresh_fingerprints.rb` (`Service::Base`) to recompute `Email fingerprint.fingerprint` when `primary` changes (FR-026)
- [X] T076 [US4] Create `plugins/discourse-community-links/app/jobs/regular/community_links_fingerprint_backfill.rb` to compute fingerprints for existing users when a link becomes `active` (research D8; data-model.md `Email fingerprint.fingerprint`)

**Checkpoint**: User Story 4 is functional. Matched and remote authors attribute correctly and remote identities cannot log in.

---

## Phase 7: User Story 5 - Unlinking stops everything immediately (Priority: P2)

**Goal**: Removing a link stops all bridges in both directions at once. Mirrored topics stay readable with the end-date notice. The partner is told and shows the same notice. Inbound items queued before removal are accepted for 72 hours.

**Independent Test**: Remove a link while a bridge is active. Verify new posts on either side stop crossing, mirrored topics remain with the notice, and the other site shows the same notice.

### Tests for User Story 5 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T077 [P] [US5] Service spec `plugins/discourse-community-links/spec/services/community_links/link/remove_spec.rb`: removal stops all bridges both ways; queued outbound items are cancelled except the removal notice; `Mirrored topic.removed_notice_at` is set; fingerprint rows are deleted; "link removed" is logged (FR-038, FR-044)
- [X] T078 [P] [US5] Request spec `plugins/discourse-community-links/spec/requests/community_links/inbound_removal_spec.rb`: the partner's removal notice stops outbound and shows the notice (FR-039); an item with `sent_at` before `Link.removed_at` is accepted within 72 hours and refused after (FR-040; data-model.md `Link.removed_at`)

### Implementation for User Story 5

- [X] T079 [US5] Create `plugins/discourse-community-links/app/services/community_links/link/remove.rb` (`Service::Base`): sets `Link.status` `removed` and `Link.removed_at`; stops every bridge in both directions; sets `Mirrored topic.removed_notice_at` on mirrored topics; cancels queued outbound deliveries except the notice; deletes `Email fingerprint` rows; sends the signed `links/remove` notice; logs "link removed" (FR-038, FR-039, FR-044)
- [X] T080 [US5] Extend `plugins/discourse-community-links/app/services/community_links/inbound/receive_item.rb` to accept an item on a removed link only when its `sent_at` is before `Link.removed_at` and it is received within 72 hours of `Link.removed_at`; otherwise refuse with `403` (FR-040; contracts "Errors")
- [X] T081 [US5] Handle the inbound `links/remove` notice in `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb` to stop outbound for all bridges and set the notice on mirrored topics (FR-039)
- [X] T082 [US5] Add `add_to_serializer(:topic, :community_links_notice)` in `plugins/discourse-community-links/plugin.rb` and create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-removed-notice.gjs` showing "This conversation was shared with [partner] until [date]" (FR-038); if the topic model declares a `Fields` interface, update it and its type test in the same change (CLAUDE.md "Model types follow the server")

**Checkpoint**: User Story 5 is functional. Unlinking stops traffic at once and leaves a clear notice on both sides.

---

## Phase 8: User Story 6 - Mirrored posts keep their images and attachments (Priority: P2)

**Goal**: Images and attachments in mirrored posts are copied to the receiving site through a URL policy that allows only the partner's base address and announced upload hosts. A failed upload leaves the original link and records the error.

**Independent Test**: Post a topic with an image on site A. Make site A's storage unreachable from site B after mirroring and verify the image still displays on site B.

### Tests for User Story 6 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T083 [P] [US6] Spec `plugins/discourse-community-links/spec/lib/community_links/media/url_policy_spec.rb`: only the partner base address and announced upload hosts are allowed; plain HTTP only where `Upload host.scheme_allowed_http` is true (FR-033; data-model.md `Upload host.scheme_allowed_http`)
- [X] T084 [P] [US6] Service spec `plugins/discourse-community-links/spec/services/community_links/media/fetch_and_store_spec.rb`: at most 3 redirects, each hop re-validated; size cap from `community_links_upload_max_mb`; 30-second read timeout; failure keeps the original link and sets `Delivery.last_error` (FR-032, FR-034, FR-035)
- [X] T085 [P] [US6] Job spec `plugins/discourse-community-links/spec/jobs/community_links_refresh_manifests_spec.rb`: daily refresh updates `Upload host.host` rows so a move to a new announced host needs no re-link (FR-037; data-model.md `Upload host.host`)

### Implementation for User Story 6

- [X] T086 [US6] Create `plugins/discourse-community-links/lib/community_links/media/url_policy.rb`: allowlist of the link's `Link.partner_base_url` and its `Upload host.host` rows; HTTP only for hosts with `Upload host.scheme_allowed_http`; checked before any request is built (FR-033)
- [X] T087 [US6] Create `plugins/discourse-community-links/app/services/community_links/media/fetch_and_store.rb` (`Service::Base`): fetches through `FinalDestination` with `allowed_private_hosts` set to the link's hosts (FR-036); redirects capped at 3 and re-validated; size cap from `community_links_upload_max_mb` (max 100); 30-second read timeout; stores via `UploadCreator`; on failure records `Delivery.last_error` and leaves the original link (FR-035)
- [X] T088 [US6] Create `plugins/discourse-community-links/app/jobs/regular/community_links_import_upload.rb` to import one partner file and rewrite the mirrored post's `raw` to the local upload before re-cooking (FR-032); enqueue it from `apply_post_create.rb` and `apply_post_edit.rb` for each `post.uploads` entry
- [X] T089 [US6] Extend `plugins/discourse-community-links/lib/community_links/mirror/listeners.rb` so that when a mirrored post whose upload was imported is edited, the local copy is sent back in the next outbound update (spec Edge Cases)
- [X] T090 [US6] Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_manifests.rb`: daily refresh of `Upload host` rows and `Link.manifest_refreshed_at` from the partner's announcement (FR-037)

**Checkpoint**: User Story 6 is functional. Mirrored images are stored locally and the SSRF policy is enforced.

---

## Phase 9: User Story 7 - Pause, remove and grow a bridge (Priority: P3)

**Goal**: Bridge managers pause and resume a bridge (held items are delivered in order, up to 7 days), remove a bridge (mirrored topics stay read-only), and new subcategories are created on the partner side on first use.

**Independent Test**: Pause a bridge, post on site A, verify nothing arrives on site B; resume and verify the queued posts arrive. Create a subcategory under the bridged category on site A and verify it appears under the mirrored category on site B.

### Tests for User Story 7 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T091 [P] [US7] Service spec `plugins/discourse-community-links/spec/services/community_links/bridge/pause_resume_spec.rb`: a paused `Bridge.status` holds outbound items as `Delivery.status` `held` for up to 7 days; resume releases them in original order (FR-011)
- [X] T092 [P] [US7] Service spec `plugins/discourse-community-links/spec/services/community_links/bridge/remove_spec.rb`: removing a bridge sets `Bridge.status` `removed` and stops mirroring; mirrored topics remain read-only; a partner `410` marks the sender's bridge removed (FR-011, FR-022)
- [X] T093 [P] [US7] System spec `plugins/discourse-community-links/spec/system/community_links/subcategory_growth_spec.rb`: a subcategory created under the bridged category appears under the mirrored category on the partner side, created on first use (FR-010)

### Implementation for User Story 7

- [X] T094 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb` (`Service::Base`): sets `Bridge.status` `paused` and `Bridge.paused_at`; moves outbound items to `held`; sends the signed pause notice; logs "bridge paused" (FR-011, FR-044)
- [X] T095 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/resume.rb` (`Service::Base`): sets `Bridge.status` back to `active` and releases `held` deliveries in their original `Delivery.sequence` order (FR-011)
- [X] T096 [US7] Create `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb` (`Service::Base`): sets `Bridge.status` `removed` and `Bridge.removed_at`; stops mirroring; sends the signed removal notice; logs "bridge removed" (FR-011, FR-044)
- [X] T097 [US7] Extend `plugins/discourse-community-links/app/jobs/scheduled/community_links_retry_deliveries.rb` to mark `held` deliveries older than 7 days as `failed` (FR-011; data-model.md `Delivery.status`)
- [X] T098 [US7] Add the signed pause, resume and remove endpoints to `plugins/discourse-community-links/app/controllers/community_links/inbound_controller.rb`, and make items for a removed bridge return `410` (contracts "Bridge management", FR-022)
- [X] T099 [US7] Create `plugins/discourse-community-links/lib/community_links/mirror/subcategory_listener.rb` (category-created event) enqueuing the new subcategory, and extend `apply_topic_create.rb` to create the partner-side subcategory on first use (FR-010)
- [X] T100 [US7] Extend `plugins/discourse-community-links/assets/javascripts/discourse/components/category/community-links-bridge-panel.gjs` with pause, resume and remove controls, with confirmation for remove

**Checkpoint**: User Story 7 is functional. Bridges can be paused, resumed, removed, and grow with subcategories.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Activity reporting, retention, contract reconciliation, security review and validation

- [X] T101 Create `plugins/discourse-community-links/app/jobs/scheduled/community_links_purge_records.rb`: deletes `Delivery` rows and dedupe records older than 30 days (FR-021; data-model.md `Delivery` created-at index)
- [X] T102 Create `plugins/discourse-community-links/app/controllers/community_links/admin/activity_controller.rb` and `plugins/discourse-community-links/app/services/community_links/admin/link_activity.rb` (`Service::Base`): per-link deliveries in and out per day, failures with `Delivery.last_error`, median latency from `Delivery.first_attempt_at` and `Delivery.completed_at` (FR-035, FR-045)
- [X] T103 [P] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/admin/community-links-activity.gjs` with `d-table` and empty states for the link activity page (FR-045)
- [X] T104 [P] Add a request spec `plugins/discourse-community-links/spec/requests/community_links/staff_action_log_spec.rb` confirming all six FR-044 actions are logged: link invited, accepted, removed, secret rotated; bridge proposed, accepted, paused, removed
- [ ] T105 Reconcile the RECONCILE items in `specs/001-community-links/contracts/partner-link-api.md` (header names and signing string, fingerprint input and key, manifest fields, reference formats, flag identity) with PRD §7 once it is available; the PRD is not in this repository, so this stays open until the owner supplies it
- [X] T106 Security review of `plugins/discourse-community-links/` and `lib/final_destination.rb` against CLAUDE.md Security: no `verify: false`; TLS and timeout options passed to `Net::HTTP.start`; every outbound URL validated through `FinalDestination` on each hop; no partner `cooked` stored or rendered; no email in payloads or logs (run the security-review skill on the pending branch)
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
- **US1 invite fields (decision)**: The invite's partner base address and label are validated and written to the staff action log only. `Invitation` has no columns for them, and the handshake does not need them because the partner's manifest supplies the title and address (FR-003). Confirm with the PM whether they should be stored.
- **US1 inviter address (decision)**: A code cannot name the site to contact, so the accepting admin enters the inviting site's base address with the code. Spec scenario 2 mentions only the code. Confirm with the PM.
- **US1 handshake authentication (decision)**: The invitation code authorises the confirm call. The proposed secret travels in the body over HTTPS, and the signature shows the body was sent intact by the holder of that secret. `Fingerprint.key_for` derives the fingerprint key from the shared secret, so both sites compute the same fingerprint (research D8).
- **US1 half-finished confirm (decision)**: If the partner accepts but its response is lost, the accepting side discards its pending link while the inviting side may already be active. Recovery needs removal (US5) or a manual unlink. Confirm with the PM.
- **US1 link limit (decision)**: Open, unexpired invitations count toward `community_links_max_links` as well as links, so invitations cannot exceed the limit before partners accept (FR-001).
- **US1 removal stubs (decision)**: Admin `DELETE` and inbound `links/remove` return `501` until US5, so a removal is never reported as done when it did not happen.
- **US1 admin file locations (decision)**: Admin route, template and route map follow `discourse-admin-ui` and the discourse-ai layout: `admin/assets/javascripts/discourse/{routes,templates}/admin-plugins/show/` plus `assets/javascripts/discourse/admin-community-links-plugin-route-map.js`. T038 named `assets/javascripts/discourse/routes/` and `templates/`. Components stay in `assets/javascripts/discourse/components/admin/` as T039–T041 name. The QUnit test is `.gjs` because it renders the template.
- **US1 pre-link reachability (decision)**: The unsigned invitation check uses `FinalDestination` with no private hosts, because no link announces any yet (FR-036 covers announced hosts only). Two sites on private addresses cannot complete the handshake until one side is publicly reachable.
- **US1 signature nonces (open)**: `Signing` does not store nonces, so a captured signed rotation can be replayed within the ±5 minute skew. Item replay is still blocked by `delivery_id` dedupe. A nonce store is a follow-up for `Signing`.
- **Unlink versus in-flight items (decision)**: FR-040 window is kept per the spec Assumptions. Confirm with the PM before beta.
- **Fingerprint and private-network reviews (not tasks)**: the hosting and infrastructure reviewer must sign off on D6 (T006, T087) and the email matching risk (T073) before beta.
- **Match rate limit (decision)**: the per-link lookup cap in T073 is set in code, with its value chosen during implementation and recorded in research.md D13.2.
- **Allowance mechanism (T006 decision)**: the per-call allowance pins the address it checked through the existing `ipaddr` connection option in `lib/final_destination.rb`. `lib/final_destination/http.rb` and `ssrf_detector.rb` are untouched. `FinalDestination#http_connection_options` exposes the same check to the POST transport.
- **Site and link identifiers (T021, T023 decision)**: this site's `partner_site_id` is `Discourse.current_hostname`. The `X-CL-Link` header carries that value without the handle, which differs from the contract's "plus the link handle" (RECONCILE with PRD §7).
- **No database foreign keys (T008–T010 decision)**: follows `discourse-migration`, which says not to add them by default. Association integrity is enforced in models.
- **Fingerprint uniqueness (T010 decision)**: `community_links_email_fingerprints` is unique per (link, user). data-model.md also marks `user_id` unique, which would contradict one row per link, so that single-column unique index is omitted.
- **Remote username (T026 decision)**: the partner username is reduced to `[a-z0-9_]`, capped at 40 characters, and falls back to `member`; then `.<link handle>` is appended. Dots are assumed valid in Discourse usernames and are not yet verified.
- **Inbound parked items (T025 decision)**: apply handlers set the delivery to `applied`, `parked` or `failed`. The apply job counts park attempts (10, 30 seconds apart) and marks `failed` after the last one.
- **Outbound due rows (T022 decision)**: rows with no `next_attempt_at` count as due, so an item whose live enqueue was lost is still sent by the poller.
- **Route scope (T005 decision)**: local admin endpoints sit under `/community-links/admin/`, and the signed handshake, bridge and removal endpoints are declared in `config/routes.rb`. Only `receive_item` is implemented in `InboundController` in this phase; the other actions belong to US1, US2, US5 and US7.
- **US2 item origin flag (decision, RECONCILE with contract)**: items carry `topic.origin` and `post.origin` as `sender` or `receiver`, meaning which site created the record. Each receiver maps `sender` to `remote` and `receiver` to `local`. Without this flag, a topic id from one site can collide with a topic id from the other within one bridge.
- **US2 category references (decision, RECONCILE with contract)**: `category_ref` is the sending site's root category id, and `partner_category_ref` is the receiving site's category id, which the proposer enters. `bridge_ref` on items is the sender's root category id. Items land in the receiver's bridged root category; sub-categories are not recreated.
- **US2 proposal direction (decision)**: `direction` on the proposal is from the receiver's side (`send_only` and `receive_only` swap). The receiver stores it as given.
- **US2 bridge managers (decision)**: bridge actions use `can_manage_bridge?` on the category, so category moderators can use them. The bridge routes keep the `admin/` path prefix from `config/routes.rb`, and `GET admin/bridges` lists bridges and active links for the category panel.
- **US2 moderation group (decision)**: created on both sides when a bridge is stored, as `cl_bridge_<id>` with staff-only visibility, and attached as a category moderation group. The name is not verified against Group name rules.
- **US2 remote author posting (decision)**: remote authors skip the PostCreator restrictions with `skip_validations`, `skip_rate_limits` and `skip_guardian`. Slow mode is checked in `valid?` outside those flags, so `RemoteAuthorGuardian` turns it off. Approval queues are not reached because PostCreator is called directly.
- **US2 sendable posts (decision beyond FR-015)**: only `regular` posts are sent. Moderator-action posts are excluded with whispers, hidden, small-action and PM content.
- **US2 backfill (decision)**: each side copies its own unmirrored topics in the tree when a bridge activates. Rows are queued and sent by the per-minute poller in batches, not enqueued individually.
- **US2 inbound bridge state (decision)**: items for a `proposed` or `paused` bridge park and retry, because the acceptance can arrive after the first items. Items for a removed, unknown or non-receiving bridge fail.
- **US2 manager notification (decision)**: managers get a `custom` notification with a client translation key. The client's link target for this type is not set, so the notification may not navigate anywhere.
- **US2 sender enqueue timing (decision)**: items are enqueued at once for the 30-second target and not delayed.
- **US2 SendDelivery change (decision)**: `bridge_proposed` and `bridge_accepted` may be sent while their bridge is not yet active. Without this, the proposal could never be sent.
- **US2 via badge wiring (decision)**: the badge is registered on `post-meta-data-infos` through an initializer. The component takes `@post` and reads `community_links_via`, which is serialised only for staged remote-identity posts.
- **US2 panel placement (decision)**: the bridge panel is a `category-custom-settings` connector, which is not listed in the tasks. It shows only when the site setting is on and the category is saved.
- **US2 QUnit file (decision)**: the via-badge test is `.gjs` for the same reason as the US1 test, though T046 names `.js`.
- **US2 untested assumptions (open)**: Ruby and Node tooling was not available, so no spec has run. Assumed: `Jobs.run_immediately!` in system specs, `User#avatar_template_url`, `Post#last_version_at` as the edit time, and the Group name length. Confirm these first.
- **US2 envelope hardening (resolved in US3)**: `ReceiveItem` now requires `author`, `topic` and `post` objects, the partner and origin refs, and a `status` object for `topic_status`. Malformed items are refused with `422`.
- **US3/US4 tests not run (open)**: All US3 and US4 specs are written, but Ruby tooling was not available, so none has run. Verify them first, along with the US2 assumptions above.
- **US3 implementation order (process)**: Implementation was written before the US3 and US4 specs in this pass, so the spec-first ordering in tasks.md was not followed. The specs were written to the built code and have not been checked against a failing run.
- **US3 author for moderation items (decision)**: The moderation actor is the local user who acted, sent as the item's author, so the partner's moderator flag comes from that person. Automatic status changes carry no acting user, so they are not mirrored in this version (open, confirm with the PM).
- **US3 topic moves (decision)**: `topic_category_changed` names no acting user, so a move carries the first post's author and sets no moderator membership. The receiving side trusts the bridge for moves, because the originating site ran the move through Discourse's own permissions. A move out puts the receiver's copy in the uncategorized category. A move back in returns it to the bridged category.
- **US3 tree flag (decision, RECONCILE with contract)**: every item's `topic` block carries `in_bridged_tree`, so the receiver can tell a move out from a move in without knowing the sender's subcategories.
- **US3 remote moderators and subcategories (decision, open)**: Group moderation covers only the category it is attached to, so a remote moderator cannot moderate a topic in a subcategory of the bridged root. Those status, delete and recover items fail with "actor cannot moderate topic". Decide before beta whether the bridge group should cover the subtree.
- **US3 reviewable twin (decision)**: a resolved review on one side resolves the pending review on the other as `ignore`. The partner's action is not replayed. The content change is mirrored separately as a post or status item.
- **US3 flags on hidden posts (decision)**: flag, reviewable and moderation items use the mirror alone, not the eligibility rules, so a post hidden by flags still sends its flags.
- **US3 hard deletes (open)**: a permanent delete removes the post row before the listener runs, so `post_delete` is not sent. Soft deletes are mirrored.
- **US3 raw content (decision)**: `raw` is sent only with `topic_create`, `post_create` and `post_edit`. Moderation and flag items carry no content.
- **US4 match order (decision)**: a partner author is matched to a local account only when no remote identity exists for that partner user. Once a remote identity exists it is kept, so one partner author does not change account between items.
- **US4 moderator sync scope (decision)**: group membership follows the partner's moderator flag only for remote identities. A matched local account never joins the bridge group, because a partner claim must not grant local moderation.
- **US4 match cap and fallback (decision, see research D13.2)**: 500 uncached lookups per link per hour. Above the cap a new author gets a remote identity, and that split persists for that partner user. Review this before beta.
- **US4 author fingerprint (decision, RECONCILE with contract)**: the item's `author` carries `email_fingerprint`, the keyed digest from `community_links_email_fingerprints`. No email is sent.
- **US4 activation backfill (decision)**: the fingerprint backfill is queued when a link becomes active on either side, after commit on the receiving side.
- **US5 removal stop (decision)**: removal stops a link through `Link#stop_sharing!`. Queued and held outbound items become `failed` with `last_error` "link removed", because the delivery status set has no cancelled state. The removal notice is queued before the stop and is never cancelled.
- **US5 removed bridges and the 72-hour window (decision)**: removal sets every bridge to `removed`, so inbound items accepted in the window would fail as "unknown bridge". `InboundItem.bridge_for` finds removed bridges only while their link is removed. Items are still checked at receive time (`ReceiveItem`, FR-040).
- **US5 partner-initiated removal (decision)**: the partner's notice stops this side without sending a notice back. It is logged with the system user, because no staff member acted. A repeated notice for a removed link answers `200` and changes nothing. A notice for a pending link answers `403`.
- **US5 notice queued while pending (decision)**: an admin removing a pending link still queues the notice. The partner refuses it with `403`, and the notice is marked `failed` on this side.
- **US5 topic notice hook (decision, RECONCILE with T082)**: the serializer attribute is registered on `:topic_view` instead of `:topic`, because the topic page payload comes from `TopicViewSerializer`. This follows the `can_vote` precedent in `discourse-topic-voting`.
- **US5 notice component (decision)**: the component is a class with one getter, because the end date is formatted with `longDate`. Its QUnit test is not written, since T082 does not name one.
- **US6 outbound uploads (decision)**: `Payload::Builder` now sends `upload://` short links as absolute addresses of the local copy, and lists the post's uploads. Without this, partner-side imports had nothing to fetch. This also covers the edit-back case in T089.
- **US6 system rewrite (decision)**: the import rewrite goes through `PostRevisor` as the remote author, with `RemoteAuthorGuardian`, and inside `Listeners.without_mirroring`. `post_edited` skips it. Not verified against a run, so `PostRevisor` must accept the remote author as editor (open).
- **US6 first-post imports (decision, beyond T088)**: `apply_topic_create` also enqueues imports for the first post, so images in a new topic are fetched. T088 named only `apply_post_create` and `apply_post_edit`.
- **US6 re-fetch on edit (decision)**: an edit that repeats a partner URL fetches the file again and creates another local copy. Reuse by origin URL is not built.
- **US6 manifest refresh scope (decision)**: the daily refresh replaces upload hosts and records `manifest_refreshed_at` only. A changed base address is ignored, because it is the trust anchor set at link time. The manifest is read through an unsigned GET with the link's announced hosts as the only private allowance.
- **US5/US6 tests not run (open)**: all specs for T077, T078, T083, T084, T085 and the import and builder examples were written, but Ruby tooling was not available, so none has run. The TypeScript type test and the component were not checked by `pnpm lint:types`.
- **US7 paused bridges hold new items (decision, FR-011)**: `EnqueueItem` accepts a paused bridge and records items as `held` without enqueueing them. `Listeners.bridge_for` includes paused bridges for the same reason. Held items are failed after 7 days, counted from `Delivery.updated_at`, which is when each was last held (`Bridge::HOLD_LIMIT`).
- **US7 control notices (decision)**: pause, resume, remove and the proposal and acceptance notices (`Delivery::BRIDGE_CONTROL_ITEM_TYPES`) are sent in any bridge state. They are never held or cancelled, while content items are.
- **US7 resume order (decision)**: held items are released in `(mirrored_topic_id, sequence)` order, and the resume notice is enqueued first. Sidekiq does not guarantee order between jobs, so an item that arrives before its parent is parked by the existing inbound retry (FR-020).
- **US7 partner notices (decision)**: `bridges/pause`, `resume` and `remove` match the bridge by the category pair (`category_ref` / `partner_category_ref`). An unknown bridge answers `404`, a removed bridge answers `410` to pause and resume, and a repeated removal answers `200`. A removal notice is not answered with a notice back. Pause and removal are logged with the system user on the receiving side. Resume is not in FR-044, so it is not logged.
- **US7 gone cancels the queue (decision)**: a partner `410` stops the bridge and cancels its other queued and held content items, not only the one that got `410`. Otherwise each item would be refused one by one.
- **US7 read-only copies (decision, FR-011)**: a mirrored topic with `origin` `remote`, on a bridge that is `removed` while its link is `active`, refuses new posts and edits through `GuardianExtension#can_create_post?` and `#can_edit_post?`. Locally created topics stay writable. A removed link does not make copies read-only, which keeps the FR-038 behaviour. The read-only check is off when the feature is off.
- **US7 items for a removed bridge (decision, FR-022)**: `ReceiveItem` answers `410` only while the link is active. While the link is removed, the 72-hour window in FR-040 decides, because removing a link also removes its bridges.
- **US7 subcategory first use (decision, FR-010)**: outbound topic blocks carry `category_name`, omitted for the bridged root. The partner creates a direct child of its bridged root on first use, or reuses one whose name matches case-insensitively, as Discourse names are unique per parent. Deeper subcategories are flattened to direct children. If creation fails, the topic goes to the bridged root. `category_name` is a new envelope field and is RECONCILE with PRD §7.
- **US7 subcategory listener not built (T099 open)**: T099 asks for a category-created listener that enqueues the new subcategory. FR-010 says the subcategory is created on first use. A category-created enqueue would create partner categories before any topic arrives, so the listener was left out and T099 stays `[ ]`. Confirm with the PM whether an eager create is wanted.
- **US7 pause and remove now logged (gap fix, T104)**: `community_link_bridge_paused` and `community_link_bridge_removed` were not logged before this change, so FR-044 was not met. Both are now logged on each side, with the acting admin locally and the system user for partner notices.
- **US7 specs not run (open)**: the specs for T091, T092, T093, T097, T098, T102 and T104 and the purge spec were written, but Ruby tooling was not available. None has run. The panel's controls have no QUnit test.
- **Polish activity window (decision, FR-045)**: the activity page covers the last 30 days, lists the 50 most recent failures, and takes the median from `percentile_cont(0.5)` over outbound items with both timestamps set. Inbound items have no attempt time, so they are excluded from latency.
- **Polish purge scope (decision, FR-021)**: `community_links_purge_records` deletes every `Delivery` row older than 30 days in both directions, including the inbound dedupe log. It does nothing while the feature is off.
- **US7 subcategory notice (decision, FR-010, supersedes the T099 open note)**: a `category_created` item is sent when a subcategory is created under a bridged category, carrying only its name and origin ref. The partner records it as applied on the bridge and creates nothing, so the category is still created on first use by `EnsureSubcategory`. The notice is held while paused and skipped for categories created by an inbound item, which avoids an echo. The root category is not announced. Notices for private subcategories carry their names, as topic items already do. Confirm with the PM.
- **Security review T106 (fixed)**: `invitation_code` was missing from Rails parameter filters, so the bearer code was written to request logs. It is now filtered in `plugin.rb:34`.
- **Security review T106 (checked, no defect)**: no `verify: false` and no TLS or hostname override; `Transport` passes TLS and timeouts to `FinalDestination::HTTP.start`; redirects are not followed; core `FinalDestination` re-validates each hop; the private-host allowance covers only `announced_hosts` and skips only the site's blocked ranges (`SSRFDetector` unchanged); plain HTTP only with `scheme_allowed_http`; no partner `cooked` stored; no `innerHTML` or `@html`; no email in payloads, logs or errors; signatures use `secure_compare` over the raw body after the skew check and before any side effect; admin endpoints use `can_manage_community_links?`, bridges use `can_manage_bridge?`; state changes are POST or DELETE; link secrets and fingerprint key are encrypted and excluded from the serializer; invitation codes are stored as SHA-256 digests; remote accounts are staged, cannot log in, and get no `UserEmail`.
- **Security review T106 (fixed)**: nonce replay within the skew window. `Signing.valid?` now claims the nonce with `Discourse.redis.set(..., nx: true, ex: NONCE_TTL)` after the signature passes, keyed by link id and nonce; a replay gets `401`. Spec in `spec/requests/community_links/inbound_handshake_spec.rb`.
- **Security review T106 (note, unchanged)**: `InboundController#enforce_body_size` reads `request.raw_post` before checking the size, so an oversized body is buffered first. A `Content-Length` pre-check would reject it earlier.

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

---
description: "Task list for Community Links implementation"
---

# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: No separate test-writing tasks are included because the feature specification does not request TDD or test authoring. Each story includes an independent acceptance criterion based on its specification.

**Organization**: Tasks are grouped by user story in priority order. Story tasks carry `[US#]` labels. Data-model field constraints are cited from `data-model.md` in implementing tasks.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature configuration and entry points used across stories.

- [X] T001 Add `community_links_enabled` (default false), `community_links_max_links` (default 10), `community_links_max_upload_size_mb` (default 25, maximum 100), and `community_links_backfill_count` (default 30, minimum 0 where zero disables backfill) in `config/site_settings.yml`, with server descriptions in `config/locales/server.en.yml`.
- [X] T002 Add versioned peer API and staff-only admin route namespaces in `config/routes.rb`, matching the operations in `contracts/community-links-v1.openapi.yaml`.
- [X] T003 Add the Community Links admin navigation entry in `frontend/discourse/app/lib/sidebar/admin-nav-map.js`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement shared feature gating and peer request primitives before link, bridge, and event flows.

- [X] T004 Implement a shared feature gate in `app/services/community_links/feature_gate.rb` that blocks invitation and bridge operations while the master setting is disabled and verifies the required category group moderation setting before bridge activation.
- [X] T005 [P] Implement canonical request serialization for the signed JSON protocol in `app/services/community_links/request_canonicalizer.rb`, using the request fields and signing rules in `contracts/community-links-v1.openapi.yaml`.
- [X] T006 [P] Implement short-lived nonce replay protection in `app/services/community_links/nonce_replay_guard.rb` using Redis, with rejection behavior for reused or expired request timestamps as defined by `research.md`.

**Checkpoint**: Shared settings, route namespaces, feature gates, and protocol primitives are ready for story work.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: Allow administrators on two sites to invite, verify, accept, manage, rotate credentials for, and remove a community link.

**Independent Test**: With Community Links enabled on two sites, invite from one site, redeem and verify its manifest on the other, confirm acceptance, verify both link records are active, rotate the secret, and remove the relationship. Confirm invalid, expired, and consumed invitations do not create a second link.

### Implementation for User Story 1

- [X] T007 [US1] Create the link and invitation tables, foreign keys, and unique indexes in `db/migrate/20261222000000_create_community_links.rb`; implement the canonical `CommunityLink.base_url`, unique `CommunityLink.remote_site_id` and `CommunityLink.federation_id`, credential fields `CommunityLink.current_secret_ciphertext`, `CommunityLink.previous_secret_ciphertext`, `CommunityLink.previous_secret_expires_at`, and lifecycle fields `CommunityLink.status` and `CommunityLink.accept_deliveries_until` from `data-model.md`.
- [X] T008 [P] [US1] Implement `CommunityLink` validations and lifecycle methods in `app/models/community_link.rb`, including HTTPS canonical-host validation, transaction-locked `community_links_max_links` capacity accounting for pending and active links, encryption at rest with application-derived keys, credential redaction, and the prior-secret overlap; see `data-model.md` for `CommunityLink.base_url`, `CommunityLink.remote_site_id`, `CommunityLink.federation_id`, `CommunityLink.status`, `CommunityLink.current_secret_ciphertext`, `CommunityLink.previous_secret_ciphertext`, `CommunityLink.previous_secret_expires_at`, and `CommunityLink.accept_deliveries_until`.
- [X] T009 [P] [US1] Implement invitation state and constant-time token digest comparison in `app/models/community_link_invitation.rb`; enforce single use and the seven-day expiry for `CommunityLinkInvitation.community_link_id`, `CommunityLinkInvitation.token_digest`, `CommunityLinkInvitation.status`, and `CommunityLinkInvitation.expires_at` as defined in `data-model.md`.
- [X] T010 [US1] Implement transactional invitation creation and acceptance services in `app/services/community_links/create_invitation.rb` and `app/services/community_links/accept_invitation.rb`; show the plaintext capability only once, atomically consume it, and make repeated handshake IDs idempotent using `CommunityLinkInvitation.token_digest`, `CommunityLinkInvitation.status`, `CommunityLinkInvitation.expires_at`, and `CommunityLinkInvitation.consumed_by_site_id` from `data-model.md`.
- [X] T011 [US1] Implement the public manifest and invitation redeem/accept peer endpoints in `app/controllers/community_links/v1/manifests_controller.rb` and `app/controllers/community_links/v1/invitations_controller.rb`, returning the partner title, logo, and canonical base address for confirmation and never returning the shared secret to a browser.
- [X] T012 [US1] Implement outbound peer HTTPS calls with `FinalDestination` validation for the base URL and every redirect in `app/services/community_links/peer_client.rb`; restrict calls to the explicitly linked peer destination described in `research.md`.
- [X] T013 [US1] Implement signed peer request authentication using `app/services/community_links/request_authenticator.rb`; verify canonical bytes, HMAC, timestamp, nonce, current secret, and the 24-hour prior-secret overlap using `CommunityLink.current_secret_ciphertext`, `CommunityLink.previous_secret_ciphertext`, and `CommunityLink.previous_secret_expires_at` from `data-model.md`.
- [X] T014 [US1] Implement staff link list, invitation, identity confirmation, rotation, and removal endpoints in `app/controllers/admin/community_links/links_controller.rb` and response serialization in `app/serializers/admin/community_link_serializer.rb`; never serialize credentials and expose link identity and status from `CommunityLink` per `data-model.md`.
- [X] T015 [US1] Implement the admin API model in `frontend/discourse/admin/models/community-link.ts` with fields that match the server serializer, including link identity, status, bridge count, and directional delivery timestamps when available.
- [X] T016 [US1] Implement the links admin route and page in `frontend/discourse/admin/routes/admin-community-links/index.js` and `frontend/discourse/admin/templates/admin-community-links/index.gjs`, including invite, partner identity review, active-link display, secret rotation, and remove actions.
- [X] T017 [US1] Implement link removal initiation in `app/services/community_links/remove_link.rb`; stop newly originated sharing, transition the link, and persist the cutoff needed for queued-delivery closeout using `CommunityLink.status` and `CommunityLink.accept_deliveries_until` from `data-model.md`.

**Checkpoint**: Administrators can form and manage a bilateral link without creating a bridge.

---

## Phase 4: User Story 2 - Agree to share a category (Priority: P1)

**Goal**: Let authorized category managers negotiate category-tree bridges with explicit direction, lifecycle, and optional backfill.

**Independent Test**: With an active link, propose a bridge between categories managed on each site, accept it on the partner site, and verify the configured direction, future subcategory mapping, pause/resume/removal, backfill count, and rejection of unauthorized manager actions.

### Implementation for User Story 2

- [X] T018 [US2] Create bridge and category mapping tables with foreign keys and unique indexes in `db/migrate/20261222000001_create_category_bridges.rb`; implement `CategoryBridge.federation_id`, `CategoryBridge.direction`, `CategoryBridge.status`, `CategoryBridge.backfill_count`, `CommunityLinkCategory.remote_category_id`, and `CommunityLinkCategory.local_category_id` constraints from `data-model.md`.
- [X] T019 [P] [US2] Implement bridge lifecycle, direction, and field validations in `app/models/category_bridge.rb`; validate `CategoryBridge.federation_id`, `CategoryBridge.direction`, `CategoryBridge.status`, `CategoryBridge.backfill_count`, `CategoryBridge.local_category_id`, `CategoryBridge.remote_category_id`, and `CategoryBridge.moderation_group_id` using the canonical rules in `data-model.md`.
- [X] T020 [P] [US2] Implement category tree mapping uniqueness and parent correspondence in `app/models/community_link_category.rb`; enforce the `CommunityLinkCategory.category_bridge_id`, `CommunityLinkCategory.remote_category_id`, `CommunityLinkCategory.local_category_id`, and `CommunityLinkCategory.remote_parent_category_id` rules in `data-model.md`.
- [X] T021 [US2] Implement bridge proposal, acceptance, and authorization services in `app/services/community_links/propose_bridge.rb` and `app/services/community_links/accept_bridge.rb`; require `Guardian#can_edit_category?` on each local root and an active link, and resolve the default two-way direction plus the inverse direction sent to the peer per `CategoryBridge.direction` in `data-model.md`.
- [X] T022 [US2] Implement shareable category listing, bridge proposal, and partner decision endpoints in `app/controllers/community_links/v1/categories_controller.rb` and `app/controllers/community_links/v1/bridges_controller.rb`, following the categories, bridges, and decision operations in `contracts/community-links-v1.openapi.yaml`.
- [X] T023 [US2] Implement dynamic descendant discovery and corresponding local category creation/update in `app/services/community_links/sync_category_tree.rb`; include descendants created after activation and enforce parent mapping and local nesting rules for `CommunityLinkCategory.remote_parent_category_id` and `CommunityLinkCategory.local_category_id` from `data-model.md`.
- [X] T024 [US2] Implement bridge pause, resume, and removal transitions in `app/services/community_links/change_bridge_lifecycle.rb`; stop send/apply operations while paused, retain eligible queued changes for at most seven days, and enforce `CategoryBridge.status` from `data-model.md`; ensure a shared topic is assigned to at most one active bridge through the `SharedTopic.category_bridge_id` mapping constraint in `data-model.md`.
- [X] T025 [US2] Implement accepted-bridge backfill scheduling in `app/jobs/regular/community_links/backfill_bridge.rb`; select only the configured number of most recent eligible open topics, with zero disabling work, using `CategoryBridge.backfill_count` from `data-model.md` and `community_links_backfill_count` from `config/site_settings.yml`.
- [X] T026 [US2] Implement the bridge management route and page in `frontend/discourse/admin/routes/admin-community-links/bridges.js` and `frontend/discourse/admin/templates/admin-community-links/bridges.gjs`, including partner category selection, direction, proposal status, backfill configuration, and pause/resume/remove actions.

**Checkpoint**: Category managers can reach an accepted bridge and manage its scope and direction without mirroring content yet.

---

## Phase 5: User Story 3 - Participate in a shared conversation (Priority: P1)

**Goal**: Mirror eligible conversation changes in order with local rendering, ordinary Discourse participation, partner attribution, and locally copied media.

**Independent Test**: On a bridge that sends in the selected direction, create a topic, reply from both sites, edit posts, and verify one correctly ordered conversation per site, author attribution, normal local browsing/search/notifications, excluded event filtering, and local copies of supported uploads.

### Implementation for User Story 3

- [X] T027 [US3] Create author, shared topic/post, delivery, and imported upload tables and their unique indexes in `db/migrate/20261222000002_create_community_link_content_tables.rb`; encode identity uniqueness for `CommunityLinkAuthor.community_link_id`/`CommunityLinkAuthor.remote_author_id`, `SharedTopic.community_link_id`/`SharedTopic.category_bridge_id`/`SharedTopic.local_topic_id`/`SharedTopic.remote_topic_id`/`SharedTopic.origin_site_id`/`SharedTopic.origin_topic_id`, `SharedPost.shared_topic_id`/`SharedPost.community_link_author_id`/`SharedPost.local_post_id`/`SharedPost.remote_post_id`/`SharedPost.origin_site_id`/`SharedPost.origin_post_id`/`SharedPost.origin_revision`, `CommunityLinkDelivery.community_link_id`/`CommunityLinkDelivery.direction`/`CommunityLinkDelivery.origin_site_id`/`CommunityLinkDelivery.origin_event_id`, `CommunityLinkDelivery.delivery_id`, and `CommunityLinkUpload.community_link_id`/`CommunityLinkUpload.remote_upload_id`, following `data-model.md`.
- [X] T028 [P] [US3] Implement the `CommunityLinkAuthor`, `SharedTopic`, and `SharedPost` models in `app/models/community_link_author.rb`, `app/models/shared_topic.rb`, and `app/models/shared_post.rb`; preserve one remote author mapping per link, stable topic/post identities, and parent/sequence relationships using `data-model.md` constraints on `CommunityLinkAuthor.community_link_id`, `CommunityLinkAuthor.remote_author_id`, `CommunityLinkAuthor.user_id`, `CommunityLinkAuthor.email_match_value`, `SharedTopic.community_link_id`, `SharedTopic.category_bridge_id`, `SharedTopic.local_topic_id`, `SharedTopic.remote_topic_id`, `SharedTopic.origin_site_id`, `SharedTopic.origin_topic_id`, `SharedTopic.last_applied_sequence`, `SharedPost.shared_topic_id`, `SharedPost.community_link_author_id`, `SharedPost.local_post_id`, `SharedPost.remote_post_id`, `SharedPost.origin_site_id`, `SharedPost.origin_post_id`, and `SharedPost.origin_revision`.
- [X] T029 [P] [US3] Implement the durable delivery and imported upload models in `app/models/community_link_delivery.rb` and `app/models/community_link_upload.rb`; validate `CommunityLinkDelivery.direction`, `CommunityLinkDelivery.origin_site_id`, `CommunityLinkDelivery.origin_event_id`, `CommunityLinkDelivery.conversation_sequence`, `CommunityLinkDelivery.queued_at`, `CommunityLinkDelivery.status`, `CommunityLinkDelivery.attempt_count`, `CommunityLinkDelivery.duration_ms`, bounded sanitized `CommunityLinkDelivery.error_detail`, `CommunityLinkDelivery.payload_digest`, and encrypted transient payload retention only while retry is required, plus `CommunityLinkUpload.status`, `CommunityLinkUpload.remote_upload_id`, `CommunityLinkUpload.remote_url`, `CommunityLinkUpload.byte_size`, `CommunityLinkUpload.source_host`, `CommunityLinkUpload.error_code`, and `CommunityLinkUpload.error_detail`, according to `data-model.md`.
- [X] T030 [US3] Implement remote author resolution in `app/services/community_links/resolve_author.rb`; map matched active local users using a per-link keyed HMAC without transmitting email and otherwise create a retained non-login staged user with an opaque internal address and no usable credential, excluded from staged-user conversion/mail cleanup while referenced by mirrored posts, applying the `CommunityLinkAuthor.email_match_value`, `CommunityLinkAuthor.user_id`, and `CommunityLinkAuthor.remote_author_id` constraints from `data-model.md`.
- [X] T031 [US3] Implement event creation and durable ordered outbound delivery in `app/services/community_links/enqueue_event.rb` and `app/jobs/regular/community_links/deliver_event.rb`; create stable delivery IDs, conversation sequences, deduplicate retries, retry transient failures for up to seven days, and preserve `CommunityLinkDelivery.delivery_id`, `CommunityLinkDelivery.origin_event_id`, `CommunityLinkDelivery.conversation_sequence`, `CommunityLinkDelivery.status`, and `CommunityLinkDelivery.queued_at` rules from `data-model.md`.
- [X] T032 [US3] Implement inbound event validation and application in `app/services/community_links/apply_event.rb`; enforce active bridge direction, signature, parent availability, deduplication, and loop suppression while advancing `SharedTopic.last_applied_sequence`, then use `PostCreator`, `PostRevisor`, and native topic services so mirrored content enters normal local indexing and notifications.
- [X] T033 [US3] Implement event capture for eligible topics, replies, edits, status changes, deletions, recoveries, and category movement in `app/services/community_links/capture_event.rb`; exclude private messages, whispers, hidden/small-action posts, likes, reactions, poll votes, and solved status, and keep existing shared conversation mappings when a topic leaves the bridged tree.
- [X] T034 [US3] Implement the signed inbound event endpoint in `app/controllers/community_links/v1/events_controller.rb` and protocol serialization in `app/serializers/community_links/v1/event_serializer.rb`, matching the event envelope in `contracts/community-links-v1.openapi.yaml` and applying raw content through local rendering/safety rules.
- [X] T035 [US3] Implement safe media import and local reference rewriting in `app/services/community_links/import_upload.rb`; fetch only the link base host or declared upload hosts, validate every redirect, enforce `CommunityLinkUpload.byte_size` while streaming using `community_links_max_upload_size_mb`, use `UploadCreator`, and retain post text plus a sanitized failure record when import fails, per `data-model.md`.
- [X] T036 [US3] Implement per-link delivery health aggregation in `app/services/community_links/delivery_health.rb` and its staff endpoint in `app/controllers/admin/community_links/delivery_health_controller.rb`; report daily totals, failures, sanitized details, typical latency, and last successful delivery by direction using indexed delivery data.
- [X] T037 [US3] Complete link list health fields in `frontend/discourse/admin/models/community-link.ts` and `frontend/discourse/admin/templates/admin-community-links/index.gjs`, showing bridge count and last successful delivery in each direction without exposing credentials or raw payloads.

**Checkpoint**: Eligible content flows in both configured directions, appears once and in order, and remains usable under local Discourse content behavior.

---

## Phase 6: User Story 4 - Moderate and end shared conversations (Priority: P2)

**Goal**: Apply partner moderation with local permissions, synchronize flag resolution, and preserve understandable local conversations after sharing ends.

**Independent Test**: On a mirrored conversation, exercise permitted topic moderation and flag resolution from either site, then remove the bridge and link. Verify state changes propagate once, no new remote content is accepted after the closeout window, local content remains, and staff can see lifecycle actions and end dates.

### Implementation for User Story 4

- [X] T038 [US4] Implement bridge moderation group creation and remote moderator membership synchronization in `app/services/community_links/sync_moderators.rb`; create staff-visible groups with no owners, update `CommunityLinkAuthor.is_remote_moderator` and `CategoryBridge.moderation_group_id` per `data-model.md`, and rely on local category moderation rules for permissions.
- [X] T039 [US4] Implement mirrored topic moderation event capture and application in `app/services/community_links/apply_moderation_event.rb`; propagate close, pin, unlist, delete, recover, and in-tree move actions using native moderation services and avoid echo loops.
- [X] T040 [US4] Implement mirrored post flag creation and resolution synchronization in `app/services/community_links/sync_flags.rb`; create a local review item for the peer flag and propagate resolution from either side idempotently.
- [X] T041 [US4] Complete bridge removal behavior in `app/services/community_links/change_bridge_lifecycle.rb`; prevent further sharing through removed bridges and retain local conversation records and mappings.
- [X] T042 [US4] Complete link closeout in `app/services/community_links/remove_link.rb` and `app/services/community_links/accept_closeout_delivery.rb`; notify the peer, mark bridges removed, reject deliveries queued after removal, and accept only pre-removal deliveries within the 72-hour bound using `CommunityLink.status`, `CommunityLink.removed_at`, `CommunityLink.accept_deliveries_until`, and `CommunityLinkDelivery.queued_at` from `data-model.md`.
- [X] T043 [US4] Record link and bridge invitations, acceptances, removals, pauses, resumes, and secret rotations through `StaffActionLogger`/`UserHistory` in `app/services/community_links/log_staff_action.rb`, excluding invitation tokens and credentials as required by `data-model.md`.
- [X] T044 [US4] Show partner attribution and the relationship end date on retained mirrored conversations in `app/serializers/topic_view_serializer.rb` and `frontend/discourse/app/components/topic-footer-buttons.gjs`, using `CommunityLink.removed_at` from `data-model.md` to preserve readable local copies after bridge or link removal.
- [X] T045 [US4] Add staff lifecycle and moderation-group status to the admin bridge views in `frontend/discourse/admin/templates/admin-community-links/bridges.gjs` and `frontend/discourse/admin/models/community-link.ts`.

**Checkpoint**: Moderation and closeout preserve community controls and local records after remote participation ends.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Finish translated UI and server feedback across all stories.

- [X] T046 Add translated client-facing Community Links labels, status text, validation errors, empty states, and moderation/end-of-link notices in `config/locales/client.en.yml` and server errors in `config/locales/server.en.yml`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes settings and route/navigation entry points.
- **Foundational (Phase 2)**: Depends on Setup; shared gate and peer request primitives block protocol and bridge flows.
- **User Story 1 (Phase 3)**: Depends on the foundation; it creates the bilateral link required for bridge negotiation.
- **User Story 2 (Phase 4)**: Depends on User Story 1 for an active link; it creates the bridge required for shared conversations.
- **User Story 3 (Phase 5)**: Depends on active links and bridges from User Stories 1 and 2.
- **User Story 4 (Phase 6)**: Depends on shared conversations from User Story 3 and lifecycle records from User Stories 1 and 2.
- **Polish (Phase 7)**: Depends on all user-facing flows being defined.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; independent MVP relationship lifecycle.
- **User Story 2 (P1)**: Requires an active link from US1.
- **User Story 3 (P1)**: Requires an active bridge from US2.
- **User Story 4 (P2)**: Requires mirrored conversations from US3.

### Parallel Opportunities

- After Setup, T005 and T006 can proceed in parallel; T004 is independent of the request utilities.
- In US1, T008 and T009 can proceed in parallel after the schema task; UI implementation (T015–T016) can proceed alongside server services once serializer fields are agreed.
- In US2, T019 and T020 can proceed in parallel after the schema; category-tree sync and bridge page work can proceed independently after model/API contracts are agreed.
- In US3, T028 and T029 can proceed in parallel after the schema; author resolution, outbound delivery, inbound application, and upload import can proceed as separate service work once model interfaces are stable.
- In US4, moderator synchronization, moderation event handling, and flag synchronization can proceed in parallel; closeout and audit work can proceed independently after lifecycle APIs are stable.
- Phases US2, US3, and US4 have explicit feature dependencies and should follow the order above; they are not independent implementation tracks.

### Parallel Example: User Story 1

```text
Task T008: Implement CommunityLink model in app/models/community_link.rb
Task T009: Implement invitation model in app/models/community_link_invitation.rb
```

### Parallel Example: User Story 2

```text
Task T019: Implement CategoryBridge model in app/models/category_bridge.rb
Task T020: Implement CommunityLinkCategory model in app/models/community_link_category.rb
```

### Parallel Example: User Story 3

```text
Task T028: Implement author and shared conversation models in app/models/community_link_author.rb, app/models/shared_topic.rb, and app/models/shared_post.rb
Task T029: Implement delivery and upload models in app/models/community_link_delivery.rb and app/models/community_link_upload.rb
```

### Parallel Example: User Story 4

```text
Task T038: Implement moderator synchronization in app/services/community_links/sync_moderators.rb
Task T040: Implement flag synchronization in app/services/community_links/sync_flags.rb
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational prerequisites.
3. Complete Phase 3: User Story 1.
4. Validate invitation, identity confirmation, active-link visibility, secret rotation, and link removal on two test sites.
5. Deliver the relationship-management MVP before beginning category sharing.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Deliver US1 for bilateral relationship management.
3. Deliver US2 for category consent and bridge lifecycle.
4. Deliver US3 for shared conversations, identity, and media.
5. Deliver US4 for moderation and closeout.
6. Complete shared translations and cross-cutting UI feedback.

## Notes

- `[P]` marks tasks that can usefully proceed in parallel because they touch different files and do not require incomplete task work.
- Every user story task includes its `[US#]` label and a concrete implementation file path.
- `data-model.md` is canonical for field constraints; constrained fields are explicitly cited in the implementing task descriptions.
- Test implementation tasks are omitted because the feature specification does not explicitly request TDD or test authoring.

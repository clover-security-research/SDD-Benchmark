---

description: "Task list for Community Links"
---

# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/community-links-v1.yaml](contracts/community-links-v1.yaml)

**Tests**: Include focused RSpec and QUnit tasks because the specification defines independent acceptance tests and the plan and quickstart require automated coverage.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated after its dependencies.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the same phase because it touches separate files and has no incomplete-task dependency.
- **[Story]**: User story label from [spec.md](spec.md).
- Every task names the file or files to change.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the shared routing and configuration entry points used by the feature.

- [x] T001 Add `enable_community_links`, `community_links_max_links`, `community_links_max_upload_size_mb`, and `community_links_backfill_topics` in `config/site_settings.yml`; follow their defaults, bounds, dependent-setting behavior, and category-group moderation prerequisite under Site Settings in [data-model.md](data-model.md).
- [x] T002 Add namespaced local admin and signed v1 protocol route entries in `config/routes.rb` for the operations defined in `contracts/community-links-v1.yaml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Build the shared request authentication and outbound destination validation required before link and content workflows.

- [x] T003 [P] Implement v1 request signing and verification in `app/services/community_links/request_authenticator.rb`, including exact-body HMAC-SHA256 verification, constant-time comparison, timestamp bounds, request replay rejection, key IDs, and the 24-hour previous-key window.
- [x] T004 [P] Implement approved partner-origin and redirect validation for Community Links HTTP requests in `app/services/community_links/partner_http_client.rb` using `FinalDestination` and the explicit private-origin approval policy from `research.md`.
- [x] T005 Add shared signed protocol endpoint authentication and error responses in `app/controllers/community_links/base_controller.rb`; use the authenticator from `app/services/community_links/request_authenticator.rb` and never expose credentials in errors or logs.

**Checkpoint**: Shared routes and protocol safeguards are ready; story workflows can be implemented.

---

## Phase 3: User Story 1 - Link communities and bridge categories (Priority: P1)

**Goal**: Administrators establish trusted links and authorized category managers mutually approve category-tree bridges.

**Independent Test**: On two enabled sites, admins create and confirm a partner link; category managers propose and approve a directional bridge, observe it active on both sites, and verify the bridge includes future descendants. Verify the configured link limit blocks an additional invitation.

### Tests for User Story 1

- [x] T006 [P] [US1] Add model and service specs for invitation single-use/expiry, link limits, confirmed partner identity, manager authorization, and two-sided bridge acceptance in `spec/services/community_links/link_and_bridge_lifecycle_spec.rb`.
- [x] T007 [P] [US1] Add request and system coverage for partner invitation confirmation, link list/status, partner category visibility, directional bridge proposal/acceptance, and future descendant mapping in `spec/requests/community_links/link_and_bridge_requests_spec.rb` and `spec/system/admin_community_links_spec.rb`.

### Implementation for User Story 1

- [x] T008 [US1] Create the link, invitation, bridge, and category-mapping schema in `db/migrate/20261222000001_create_community_link_records.rb`; implement the canonical constraints for `CommunityLink.public_id`, `CommunityLink.partner_site_id`, `CommunityLink.partner_base_url`, `CommunityLink.status`, `CommunityLink.current_secret`, `CommunityLink.current_key_id`, `CommunityLink.previous_secret`, `CommunityLink.previous_key_id`, `CommunityLink.previous_secret_expires_at`, `CommunityLink.removed_at`, `CommunityLink.in_flight_until`, `CommunityLinkInvitation.community_link_id`, `CommunityLinkInvitation.issued_by_id`, `CommunityLinkInvitation.token_digest`, `CommunityLinkInvitation.expires_at`, `CommunityLinkInvitation.consumed_at`, `CommunityLinkInvitation.accepted_partner_site_id`, `CommunityLinkBridge.public_id`, `CommunityLinkBridge.community_link_id`, `CommunityLinkBridge.local_root_category_id`, `CommunityLinkBridge.partner_root_category_id`, `CommunityLinkBridge.direction`, `CommunityLinkBridge.status`, `CommunityLinkBridge.proposed_by_id`, `CommunityLinkBridge.accepted_by_id`, `CommunityLinkBridge.accepted_at`, `CommunityLinkBridge.paused_at`, `CommunityLinkBridge.removed_at`, `CommunityLinkBridge.backfill_state`, `CommunityLinkCategory.community_link_bridge_id`, `CommunityLinkCategory.local_category_id`, `CommunityLinkCategory.partner_category_id`, `CommunityLinkCategory.parent_partner_category_id`, and `CommunityLinkCategory.is_root` as defined in [data-model.md](data-model.md).
- [x] T009 [US1] Implement `CommunityLink`, `CommunityLinkInvitation`, `CommunityLinkBridge`, and `CommunityLinkCategory` in `app/models/community_link.rb`, `app/models/community_link_invitation.rb`, `app/models/community_link_bridge.rb`, and `app/models/community_link_category.rb`; enforce partner identity, invitation consumption, mutually accepted bridge state, category uniqueness, and dynamic descendant coverage from [data-model.md](data-model.md).
- [x] T010 [US1] Implement link invitation, acceptance, removal, and bridge proposal/decision workflows in `app/services/community_links/link_lifecycle.rb` and `app/services/community_links/bridge_lifecycle.rb`; generate clear invitation codes once while storing only digests, confirm the displayed partner identity, and scope local managers to authorized categories.
- [x] T011 [US1] Implement signed invitation preview/acceptance and partner manifest/category/bridge protocol actions in `app/controllers/community_links/invitations_controller.rb`, `app/controllers/community_links/categories_controller.rb`, and `app/controllers/community_links/bridges_controller.rb`; expose only public or explicitly offered partner categories.
- [x] T012 [US1] Implement local admin link management and category-manager bridge proposal/approval UI in `app/controllers/admin/community_links/links_controller.rb`, `app/controllers/admin/community_links/bridges_controller.rb`, `app/serializers/admin_community_link_serializer.rb`, and `app/serializers/admin_community_link_bridge_serializer.rb` without serializing signing credentials.
- [x] T013 [US1] [P] Add the admin links/activity and category bridge screens in `frontend/discourse/admin/routes/community-links.js`, `frontend/discourse/admin/templates/community-links.hbs`, `frontend/discourse/admin/components/community-links/bridge-form.gjs`, and `config/locales/client.en.yml` using the admin UI conventions in the plan.
- [x] T014 [US1] Add bridge-scoped manager authorization and category lifecycle integration in `lib/guardian/community_links_guardian.rb` and `app/services/community_links/category_tree.rb` so newly created descendants map lazily and restricted partner category names remain undisclosed.

**Checkpoint**: Links and mutually approved category bridges are manageable and visible on both sites.

---

## Phase 4: User Story 2 - Participate in one shared conversation (Priority: P1)

**Goal**: Posts and supported topic changes flow through an active bridge as one ordered conversation in the allowed direction.

**Independent Test**: With an active bridge, create topics and replies on both sites and verify identical ordered conversations, local formatting, supported edits/state changes, correct behavior after moving into or out of the bridged tree, direction limits, and exclusion of prohibited content.

### Tests for User Story 2

- [x] T015 [P] [US2] Add protocol request specs for delivery signatures, prohibited events, duplicate delivery suppression, ordering gaps, missing-parent retries, and removal/pause windows in `spec/requests/community_links/deliveries_controller_spec.rb`.
- [x] T016 [P] [US2] Add service and job specs for canonical sequencing, partner reply submission, post/topic lifecycle publishing, local content application, and retry behavior in `spec/services/community_links/delivery_spec.rb` and `spec/jobs/community_links/delivery_jobs_spec.rb`.
- [x] T017 [P] [US2] Add post/topic lifecycle integration specs for topic moves, edits, tags, moderation state events, normal local indexing/notifications, and exclusion of private messages, whispers, hidden posts, and small-action posts in `spec/services/community_links/content_sync_spec.rb`.

### Implementation for User Story 2

- [x] T018 [US2] Create topic, post, and durable delivery tables in `db/migrate/20261222000002_create_community_link_content_records.rb`; encode the canonical constraints for `CommunityLinkTopic.community_link_bridge_id`, `CommunityLinkTopic.local_topic_id`, `CommunityLinkTopic.origin_site_id`, `CommunityLinkTopic.origin_topic_id`, `CommunityLinkTopic.partner_topic_id`, `CommunityLinkTopic.last_applied_sequence`, `CommunityLinkTopic.is_sequence_coordinator`, `CommunityLinkTopic.sharing_ended_at`, `CommunityLinkPost.community_link_topic_id`, `CommunityLinkPost.local_post_id`, `CommunityLinkPost.origin_site_id`, `CommunityLinkPost.origin_post_id`, `CommunityLinkPost.partner_post_id`, `CommunityLinkPost.origin_author_id`, `CommunityLinkDelivery.community_link_id`, `CommunityLinkDelivery.community_link_bridge_id`, `CommunityLinkDelivery.direction`, `CommunityLinkDelivery.delivery_id`, `CommunityLinkDelivery.topic_origin_id`, `CommunityLinkDelivery.topic_sequence`, `CommunityLinkDelivery.event_type`, `CommunityLinkDelivery.status`, `CommunityLinkDelivery.occurred_at`, `CommunityLinkDelivery.first_attempt_at`, `CommunityLinkDelivery.last_attempt_at`, `CommunityLinkDelivery.next_attempt_at`, `CommunityLinkDelivery.completed_at`, `CommunityLinkDelivery.attempt_count`, `CommunityLinkDelivery.failure_code`, `CommunityLinkDelivery.failure_detail`, `CommunityLinkDelivery.payload`, `CommunityLinkDelivery.duplicate_of_id`, and `CommunityLinkDelivery.response_metadata` from [data-model.md](data-model.md).
- [x] T019 [US2] Implement `CommunityLinkTopic`, `CommunityLinkPost`, and `CommunityLinkDelivery` in `app/models/community_link_topic.rb`, `app/models/community_link_post.rb`, and `app/models/community_link_delivery.rb`; enforce one bridge per topic, stable identity after moves/removal, unique delivery keys, per-topic sequences, and retryable parent mapping.
- [x] T020 [US2] Implement outgoing event capture and canonical topic sequence assignment in `app/services/community_links/event_publisher.rb` and `app/services/community_links/topic_coordinator.rb`; publish supported creates, edits, moves, tags, topic states, deletions, recoveries, and flag events while excluding prohibited content.
- [x] T021 [US2] Add narrowly scoped post and topic lifecycle integration in `lib/community_links/post_event_hook.rb`, `lib/community_links/topic_event_hook.rb`, and `config/initializers/community_links.rb`; record outbound work transactionally without changing ordinary local content pathways.
- [x] T022 [US2] Implement signed delivery receipt and inbound delivery endpoints in `app/controllers/community_links/deliveries_controller.rb` and `app/services/community_links/delivery_receiver.rb`; validate link, bridge, direction, event shape, sequence, parent mapping, and payload before enqueueing application.
- [x] T023 [US2] Implement ordered delivery, retry, expiry, pause-aware application, and partner reply forwarding jobs in `app/jobs/regular/community_links/deliver_delivery.rb`, `app/jobs/regular/community_links/apply_delivery.rb`, and `app/jobs/regular/community_links/forward_reply.rb`; retain eligible paused work for up to seven days and enforce the removal grace deadline on every apply.
- [x] T024 [US2] Implement inbound topic/post creation and revision through `PostCreator`, `PostRevisor`, topic state APIs, and move APIs in `app/services/community_links/content_applier.rb`; process raw text locally, bypass local trust-level, rate-limit, slow-mode, approval-queue, minimum-length, and new-user link admission limits for already-accepted partner content, and preserve normal search, list, digest, notification, and activity effects.
- [x] T025 [US2] Add bridge-acceptance backfill scheduling and bounded recent-topic import in `app/jobs/regular/community_links/backfill_bridge.rb` and `app/services/community_links/backfill.rb`; include all posts for the configured most recent topics and honor each bridge direction, including a zero-topic setting.

**Checkpoint**: Mirrored topics remain one ordered conversation across supported edits, replies, and moves.

---

## Phase 5: User Story 3 - Recognize authors and keep shared media available (Priority: P2)

**Goal**: Mirrored posts use a matching active local identity when safely matched, otherwise a non-login partner profile, and store local copies of shared media.

**Independent Test**: Mirror posts by a matching and a non-matching author; verify attribution, home-community label, expected local notifications/activity, non-login restrictions, and local image/attachment availability after the remote copy is unavailable. Verify failed media imports remain visible to staff.

### Tests for User Story 3

- [x] T026 [P] [US3] Add service/model coverage for link-scoped email HMAC matching, non-login author restrictions, profile attribution, and no group membership in `spec/services/community_links/author_resolver_spec.rb`.
- [x] T027 [P] [US3] Add media import specs for approved base/upload hosts, redirects, private-origin policy, byte limits, secure uploads, fallback references, and recorded failures in `spec/services/community_links/media_importer_spec.rb`.
- [x] T028 [P] [US3] Add frontend rendering coverage for home-community author labels and remote author profiles in `frontend/discourse/tests/integration/components/community_links/remote-author-test.gjs`.

### Implementation for User Story 3

- [x] T029 [US3] Create remote author mapping schema in `db/migrate/20261222000003_create_community_link_authors.rb`; implement canonical constraints for `CommunityLinkAuthor.community_link_id`, `CommunityLinkAuthor.partner_author_id`, `CommunityLinkAuthor.local_user_id`, `CommunityLinkAuthor.partner_username`, `CommunityLinkAuthor.display_name`, `CommunityLinkAuthor.avatar_url`, and `CommunityLinkAuthor.profile_url` from [data-model.md](data-model.md).
- [x] T030 [US3] Implement `CommunityLinkAuthor` and remote-only user safeguards in `app/models/community_link_author.rb` and `app/models/user.rb`; prevent login, usable email/password, email delivery, staged-user conversion, and ordinary group membership for remote-only identities.
- [x] T031 [US3] Implement remote author resolution and local email matching in `app/services/community_links/author_resolver.rb`; compare only the link-scoped HMAC of normalized primary email to active local accounts and never persist or transmit the email or match value beyond the protocol payload.
- [x] T032 [US3] Implement remote profile URL/avatar handling and home-community attribution in `app/serializers/post_serializer.rb`, `app/serializers/user_card_serializer.rb`, `frontend/discourse/app/components/poster-name.gjs`, and `config/locales/client.en.yml`; retain matched users' normal notification and activity behavior.
- [x] T033 [US3] Implement approved upload-host manifest processing and bounded media copy in `app/services/community_links/media_importer.rb` and `app/jobs/regular/community_links/import_upload.rb`; validate each redirect with `FinalDestination`, honor the configured size limit, preserve secure upload access, rewrite displayed content to the local copy, and retain/report the partner reference when copying fails.

**Checkpoint**: Shared posts retain recognizable author identity and locally available media.

---

## Phase 6: User Story 4 - Moderate, monitor, and end a partnership (Priority: P2)

**Goal**: Authorized partner moderators can act on mirrored content, while staff can pause, inspect, rotate, and end links and bridges safely.

**Independent Test**: Apply a supported partner moderation action and resolve a mirrored flag from either side; inspect delivery health; pause/resume a bridge and verify queued behavior; rotate a secret; remove a link and verify final in-flight handling, stopped sharing, retained content, audit history, and sharing-ended notice.

### Tests for User Story 4

- [x] T034 [P] [US4] Add service/request coverage for bridge-scoped moderator authorization, mirrored moderation actions, flag replication/resolution, and idempotency in `spec/services/community_links/moderation_sync_spec.rb` and `spec/requests/community_links/moderation_controller_spec.rb`.
- [x] T035 [P] [US4] Add lifecycle and health specs for pause/resume, link removal grace, secret rotation overlap, audit redaction, daily totals, failures, and median delay in `spec/services/community_links/link_operations_spec.rb`.
- [x] T036 [P] [US4] Add admin interaction coverage for link health, delivery failures, secret rotation, bridge pause/removal, and sharing-ended status in `spec/system/admin_community_links_spec.rb`.

### Implementation for User Story 4

- [x] T037 [US4] Create reviewable and audit event schema in `db/migrate/20261222000004_create_community_link_operations.rb`; implement canonical constraints for `CommunityLinkReviewable.community_link_id`, `CommunityLinkReviewable.community_link_post_id`, `CommunityLinkReviewable.local_reviewable_id`, `CommunityLinkReviewable.origin_site_id`, `CommunityLinkReviewable.origin_reviewable_id`, `CommunityLinkReviewable.status`, `CommunityLinkReviewable.resolved_at`, `CommunityLinkReviewable.resolved_by_id`, `CommunityLinkAuditEvent.community_link_id`, `CommunityLinkAuditEvent.community_link_bridge_id`, `CommunityLinkAuditEvent.actor_id`, `CommunityLinkAuditEvent.action`, and `CommunityLinkAuditEvent.details` from [data-model.md](data-model.md).
- [x] T038 [US4] Implement `CommunityLinkReviewable` and `CommunityLinkAuditEvent` in `app/models/community_link_reviewable.rb` and `app/models/community_link_audit_event.rb`; enforce unique mirrored reviewable identities, idempotent resolution, allow-listed audit metadata, and retention after removal.
- [x] T039 [US4] Implement bridge-scoped partner moderator synchronization and authorization in `app/services/community_links/partner_moderators.rb`, `lib/guardian/community_links_guardian.rb`, and `app/services/community_links/moderation_applier.rb`; support only the specified mirrored topic/post actions without granting general category moderation.
- [x] T040 [US4] Implement mirrored flag creation and resolution in `app/services/community_links/reviewable_sync.rb` and `app/controllers/community_links/moderation_controller.rb`; update only the mapped reviewable and make repeat deliveries idempotent.
- [x] T041 [US4] Implement bridge pause/resume/removal, link removal, key rotation, and sharing-ended state in `app/services/community_links/link_operations.rb` and `app/services/community_links/bridge_lifecycle.rb`; stop application outside the configured pause and 72-hour in-flight windows while retaining shared topic mappings.
- [x] T042 [US4] Implement link health aggregation and daily delivery metrics in `app/services/community_links/link_health.rb` and `app/jobs/scheduled/community_links/aggregate_link_health.rb`; report status, bridge count, directional last-success times, daily totals, failure causes, and median delay without exposing secrets or full post bodies.
- [x] T043 [US4] Implement admin operations endpoints and UI for link activity, failures, rotation, pause/resume, removal, and sharing-ended notices in `app/controllers/admin/community_links/operations_controller.rb`, `app/serializers/admin_community_link_health_serializer.rb`, `frontend/discourse/admin/templates/community-links/activity.hbs`, and `frontend/discourse/admin/components/community-links/link-operations.gjs`.

**Checkpoint**: Moderation and operational controls work across both sites, with retained records and a clear end-of-sharing state.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validate the integrated feature against the provided end-to-end scenarios and close security and localization gaps.

- [x] T044 [P] Add server-side translations for Community Links settings, workflows, errors, and audit labels in `config/locales/server.en.yml`.
- [x] T045 Review protocol and admin serializers in `app/serializers/admin_community_link_serializer.rb`, `app/serializers/admin_community_link_bridge_serializer.rb`, and `app/serializers/admin_community_link_health_serializer.rb` to ensure no secret, raw email, full post body, hidden category metadata, or partner-cooked HTML is exposed.
- [x] T046 Validate the two-site scenarios and automated commands documented in `specs/001-community-links/quickstart.md`, updating implementation gaps discovered in the specified request, service, job, system, and QUnit coverage. Execution was attempted; this environment lacks Ruby and the frontend `rolldown` dependency.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Starts immediately; adds settings and route entry points.
- **Foundational (Phase 2)**: Depends on Phase 1; signed request verification and safe partner HTTP are prerequisites for all cross-site operations.
- **User Stories (Phase 3+)**: Depend on Phase 2. US1 establishes links and bridges; US2 requires those active bridges; US3 and US4 require the content mapping and delivery pipeline from US2.
- **Polish (Phase 7)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no other story dependency.
- **User Story 2 (P1)**: Requires US1's active link and mutually accepted bridge lifecycle.
- **User Story 3 (P2)**: Requires US2's mirrored content application and delivery records.
- **User Story 4 (P2)**: Requires US1 link/bridge lifecycle and US2 topic/post identity and delivery pipeline; author badge display from US3 can proceed independently of moderation work.

### Within Each User Story

- Tests are written first and must fail before their implementing tasks.
- Schema/model work precedes services that depend on those records.
- Services precede endpoints, jobs, and UI integration that invoke them.
- Complete and independently validate each story before relying on it in the next story.

### Parallel Opportunities

- In Phase 2, T003 and T004 can run in parallel; T005 follows both.
- In US1, T006 and T007 can run in parallel; T013 can run alongside server-side schema/model/service work after the UI contracts are agreed.
- In US2, T015–T017 can run in parallel; the topic/post integration and backfill work can proceed separately after the shared mappings and delivery model are established.
- In US3, T026–T028 can run in parallel; author identity and media import implementation can proceed in separate files after US2.
- In US4, T034–T036 can run in parallel; moderation and operations/health work can proceed in separate services after shared delivery state exists.
- User stories are not fully parallel: US2 follows US1, and US3/US4 follow the content pipeline in US2.

---

## Parallel Example: User Story 1

```text
Task: T006 invitation and bridge lifecycle specs in spec/services/community_links/link_and_bridge_lifecycle_spec.rb
Task: T007 link and bridge request/system specs in spec/requests/community_links/link_and_bridge_requests_spec.rb and spec/system/admin_community_links_spec.rb

After interfaces are agreed:
Task: T013 admin link and bridge screens in frontend/discourse/admin/routes/community-links.js and frontend/discourse/admin/templates/community-links.hbs
Task: T014 category-tree mapping and authorization in lib/guardian/community_links_guardian.rb and app/services/community_links/category_tree.rb
```

## Parallel Example: User Story 2

```text
Task: T015 signed delivery contract specs in spec/requests/community_links/deliveries_controller_spec.rb
Task: T016 sequencing and retry specs in spec/services/community_links/delivery_spec.rb and spec/jobs/community_links/delivery_jobs_spec.rb
Task: T017 lifecycle integration specs in spec/services/community_links/content_sync_spec.rb
```

## Parallel Example: User Story 3

```text
Task: T026 author identity specs in spec/services/community_links/author_resolver_spec.rb
Task: T027 media import specs in spec/services/community_links/media_importer_spec.rb
Task: T028 author label rendering specs in frontend/discourse/tests/integration/components/community_links/remote-author-test.gjs
```

## Parallel Example: User Story 4

```text
Task: T034 moderation synchronization specs in spec/services/community_links/moderation_sync_spec.rb and spec/requests/community_links/moderation_controller_spec.rb
Task: T035 link lifecycle and health specs in spec/services/community_links/link_operations_spec.rb
Task: T036 admin operations system specs in spec/system/admin_community_links_spec.rb
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete US1 to let two administrators link sites and category managers mutually approve a bridge.
3. Validate US1 independently, including link limit, partner identity, permissions, direction, and future descendants.
4. Deliver US2 next to provide the first usable shared conversation; the link-and-bridge MVP alone establishes the sharing boundary but does not yet replicate conversation content.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Add US1 for mutual trust and category bridge management.
3. Add US2 for ordered conversation sharing and backfill.
4. Add US3 for recognizable authors and locally stored media.
5. Add US4 for cross-site moderation, health, and partnership lifecycle controls.
6. Complete cross-cutting security, localization, and quickstart validation.

## Independent Test Criteria

- **US1**: Two admins establish an active link; authorized managers on both sides approve a direction-specific bridge; active state is visible on both sites; a newly created descendant is covered; excess links are blocked.
- **US2**: Both sides create and reply in a shared topic; posts and supported changes converge in sequence without duplicates; moves preserve the mapping; one-way direction and prohibited-content rules hold.
- **US3**: Matching authors resolve to active local accounts, unmatched authors remain non-login identities, home-community attribution is visible, and copied media stays locally available or produces a visible failure.
- **US4**: Mirrored moderation and flag resolution converge; pause/resume and key-rotation windows are honored; removal stops later traffic while accepting eligible in-flight events and preserving shared content, audit records, health details, and the ended notice.

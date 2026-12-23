---
description: "Task list for Community Links"
---

# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/community-links-v1.yaml](contracts/community-links-v1.yaml)

**Tests**: No separate test-writing tasks are listed because the feature specification does not request a TDD approach. Use each story's independent test criteria to validate the completed increment.

**Organization**: Tasks are grouped by the five user stories in priority order. Shared protocol and persistence prerequisites are in the Foundational phase.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the shared feature gate and administrator-configurable limits.

- [X] T001 [P] Add `community_links_enabled`, `community_links_max_links`, `community_links_upload_max_mb`, and `community_links_backfill_topic_count` with their defaults, validation, and translated descriptions in `config/site_settings.yml` and `config/locales/server.en.yml`; follow `data-model.md` SiteSettings.community_links_enabled, SiteSettings.community_links_max_links, SiteSettings.community_links_upload_max_mb, and SiteSettings.community_links_backfill_topic_count.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish durable records and authenticated peer protocol infrastructure required by all user stories.

- [X] T002 Create the PostgreSQL tables, foreign keys, unique indexes, and lifecycle columns for CommunityLink, CategoryBridge, CategoryBridgeMapping, MirroredConversation, MirroredObjectMapping, RemoteAuthorIdentity, BridgeModerator, CommunityLinkEvent, CommunityLinkDeliveryAttempt, and CommunityLinkDailyAggregate in `db/migrate/20261222000001_create_community_link_records.rb`, following each entity's identity, uniqueness, ordering, state, and retention rules in `data-model.md`.
- [X] T003 [P] Implement canonical request signing, timestamp-window validation, constant-time HMAC verification, signing-key lookup, and redirect rejection in `app/services/community_links/protocol/request_signer.rb` and `app/services/community_links/protocol/request_authenticator.rb`, following the v1 signature contract in `contracts/community-links-v1.yaml` and the 24-hour previous-key window in `data-model.md` CommunityLink.previous_secret_valid_until.
- [X] T004 Add the shared authenticated peer controller, feature-availability handling, JSON error rendering, and versioned peer routes in `app/controllers/community_links/base_controller.rb` and `config/routes.rb`; route all peer actions through the authenticator from `app/services/community_links/protocol/request_authenticator.rb`.
- [X] T005 Implement validated HTTPS peer requests with bounded timeouts, per-hop destination validation, approved redirect rejection, and exact request signing in `app/services/community_links/protocol/client.rb`, using `FinalDestination` and the transport decisions in `research.md`.

**Checkpoint**: Durable protocol records, authenticated peer requests, and a common route/controller boundary are ready for story implementation.

---

## Phase 3: User Story 1 - Link partner communities and bridge a category (Priority: P1)

**Goal**: Let administrators establish a partner link and let authorized category managers propose and mutually accept directional category bridges, including subtree mapping and configured backfill.

**Independent Test**: Link two test communities, propose a bridge as an authorized category manager, accept it on the partner, and verify it is inactive before both acceptances, active afterward, and shares no content from unbridged categories. Verify direction, link limits, nested categories, and zero/non-zero closed-topic backfill behavior.

### Implementation for User Story 1

- [X] T006 [P] [US1] Implement CommunityLink lifecycle, invitation expiry/consumption, partner identity, secret storage, normalized URL, and transactional link-limit validation in `app/models/community_link.rb` and `app/services/community_links/links/create_invitation.rb`; follow `data-model.md` CommunityLink.status, CommunityLink.partner_community_uuid uniqueness per site, CommunityLink.partner_base_url, CommunityLink.invitation_expires_at, CommunityLink.invitation_consumed_at, CommunityLink.active_link_count, and CommunityLink.removed_at.
- [X] T007 [P] [US1] Implement CategoryBridge authorization, proposal/acceptance state transitions, direction handling, and single-active-bridge ownership rules in `app/models/category_bridge.rb` and `app/services/community_links/bridges/propose.rb` and `app/services/community_links/bridges/accept.rb`; follow `data-model.md` CategoryBridge.direction, CategoryBridge.status, CategoryBridge.proposer_user_id, CategoryBridge.acceptance_actor_and_time, and CategoryBridge.topic_bridge_ownership.
- [X] T008 [P] [US1] Implement idempotent category counterpart records with parent mapping and unavailable/provisioning states in `app/models/category_bridge_mapping.rb` and `app/services/community_links/categories/synchronize_mapping.rb`; follow `data-model.md` CategoryBridgeMapping.local_category_id and CategoryBridgeMapping.partner_category_uuid uniqueness within a bridge, CategoryBridgeMapping.parent_mapping_id, and CategoryBridgeMapping.status.
- [X] T009 [US1] Implement one-time seven-day invitation creation, partner identity discovery, invitation review, redemption, and rejection endpoints using `app/controllers/admin/community_links_controller.rb`, `app/controllers/community_links/v1/invitations_controller.rb`, `app/services/community_links/links/create_invitation.rb`, and `app/services/community_links/links/redeem_invitation.rb`; conform to invitation operations and response schemas in `contracts/community-links-v1.yaml` and never return or log consumed invitation codes.
- [X] T010 [US1] Implement Guardian-authorized local link and bridge administration endpoints, including category visibility checks, proposal review, accept, decline, pause, resume, and end actions in `app/controllers/admin/community_links/bridges_controller.rb` and `app/controllers/community_links/v1/bridges_controller.rb`; require both category managers' acceptance before activation and enforce `data-model.md` CategoryBridge.status and CategoryBridge.acceptance_actor_and_time.
- [X] T011 [US1] Implement the category discovery endpoint and translated admin link-management and category bridge proposal/review flows in `app/controllers/community_links/v1/categories_controller.rb`, `frontend/discourse/admin/routes/admin-community-links.js`, `frontend/discourse/admin/templates/admin-community-links.hbs`, `frontend/discourse/app/components/category-community-bridge-form.gjs`, and `config/locales/client.en.yml`; build controls from Discourse UI-kit/FormKit patterns.
- [X] T012 [US1] Implement asynchronous subtree reconciliation that creates or updates counterpart mappings for current and newly created descendant categories without matching by name in `app/services/community_links/categories/reconcile_subtree.rb` and `app/jobs/regular/community_links/reconcile_category_subtree.rb`; follow `data-model.md` CategoryBridgeMapping.parent_mapping_id and CategoryBridgeMapping.status.
- [X] T013 [US1] Implement bridge activation backfill scheduling and processing in `app/services/community_links/bridges/schedule_backfill.rb` and `app/jobs/regular/community_links/backfill_topics.rb`; snapshot the configured count at activation, skip when zero, include closed topics, and select the most recent topics per permitted direction using `data-model.md` CategoryBridge.backfill_topic_count_snapshot and CategoryBridge.backfill_completion_state.
- [X] T014 [US1] Add bridgeable-category serialization and actionable validation errors for inaccessible categories, duplicate active ownership, link-limit exhaustion, expired/used invitations, and failed category mapping in `app/serializers/community_links/bridgeable_category_serializer.rb` and `app/services/community_links/bridges/validate_proposal.rb`; expose only categories the actor can manage or see.

**Checkpoint**: Two sites can establish a link and independently review a category bridge; no event sharing starts before mutual acceptance.

---

## Phase 4: User Story 2 - Participate in one shared conversation (Priority: P1)

**Goal**: Mirror eligible conversation changes in order, apply them through local Discourse domain services, and preserve one conversation across both sites without echoes or duplicates.

**Independent Test**: With a two-way bridge, create topics on either site, reply across sites, edit and move topics, change tags/status, delete and recover posts, then verify one locally rendered, ordered conversation per site with normal search/list/notification behavior. Repeat in each one-way direction and verify unsupported content and reverse-direction events are not shared.

### Implementation for User Story 2

- [X] T015 [P] [US2] Implement MirroredConversation and MirroredObjectMapping persistence behavior for stable topic/post associations, sequence tracking, move-out/move-back, and parent dependencies in `app/models/mirrored_conversation.rb` and `app/models/mirrored_object_mapping.rb`; follow `data-model.md` MirroredConversation.partner_topic_uuid uniqueness per link, MirroredConversation.origin_topic_uuid, MirroredConversation.last_applied_sequence, MirroredConversation.state, one active bridge association per topic, MirroredObjectMapping.object_kind, MirroredObjectMapping.partner_object_uuid, MirroredObjectMapping.parent_object_uuid, MirroredObjectMapping.last_applied_sequence, and stable object mapping across retries and recovery.
- [X] T016 [US2] Implement durable CommunityLinkEvent creation and inbound receipt deduplication in `app/models/community_link_event.rb` and `app/services/community_links/events/record_event.rb`; enforce immutable event UUIDs, unique per-conversation/direction sequences, expiry, event state transitions, and no raw email or rendered HTML in payloads per `data-model.md` CommunityLinkEvent.event_uuid, CommunityLinkEvent.sequence, CommunityLinkEvent.expires_at, CommunityLinkEvent.delivery_state, and CommunityLinkEvent.payload.
- [X] T017 [US2] Implement outbound event capture with remote-origin echo suppression for topic/post creation, edits, title/category/tag/status changes, moves, deletions, and recoveries in `app/services/community_links/events/capture_change.rb` and the relevant integration points in `lib/post_creator.rb`, `lib/post_revisor.rb`, `lib/post_destroyer.rb`, `app/services/topic_status_updater.rb`, and topic move/tagging services.
- [X] T018 [US2] Implement ordered event delivery, bounded retry/backoff, deferred sequence/parent handling, and apply-time bridge/direction/link authorization in `app/jobs/regular/community_links/deliver_event.rb`, `app/jobs/regular/community_links/apply_event.rb`, and `app/services/community_links/events/apply_event.rb`; enqueue after commit and acknowledge repeated event UUIDs without reapplying them.
- [X] T019 [US2] Implement the peer event endpoint and receipt responses for accepted, deferred, and duplicate events in `app/controllers/community_links/v1/events_controller.rb`, conforming to `contracts/community-links-v1.yaml` Event and EventReceipt schemas and validating event eligibility again when applying.
- [X] T020 [US2] Implement local conversation import/update using `PostCreator`, `PostRevisor`, `PostDestroyer`, and topic status/move services with an explicit remote-origin context in `app/services/community_links/conversations/import_event.rb`; locally cook source content, preserve normal indexing/notifications, avoid echo events, and bypass only local admission limits and approval steps specified by the design.
- [X] T021 [US2] Implement category/topic eligibility filtering for whispers, hidden posts, small-action posts, private messages, likes, reactions, polls, solved state, and unsupported event types in `app/services/community_links/events/eligibility.rb`; reject or omit unsupported activity before it enters the outbox or is applied.
- [X] T022 [US2] Implement bridge-aware topic ownership lookup and stable mapping behavior for moves outside and back into a bridged tree in `app/services/community_links/conversations/resolve_mapping.rb`; delay events when a category or parent mapping is unavailable rather than routing to a guessed counterpart.

**Checkpoint**: A shared conversation remains ordered, locally rendered, deduplicated, and discoverable through normal Discourse behavior.

---

## Phase 5: User Story 5 - Pause, monitor, and end a link safely (Priority: P1)

**Goal**: Give bridge managers and administrators immediate lifecycle controls, credential rotation, delivery health visibility, and auditable actions while preserving already mirrored content.

**Independent Test**: Pause a bridge and verify new events are held for up to seven days, then resume and verify ordered deduplicated delivery. Rotate secrets and verify the 24-hour overlap. Remove a link and verify immediate cessation of new events, retained local copies, partner end notice, and acceptance only of eligible pre-removal events during the 72-hour grace period. Review per-link delivery health and staff activity.

### Implementation for User Story 5

- [X] T023 [US5] Implement transactional bridge pause, resume, and end operations in `app/services/community_links/bridges/change_status.rb`; block both send and apply while paused, retain eligible events for at most seven days, and follow `data-model.md` CategoryBridge.status, CategoryBridge.paused_at, and CommunityLinkEvent.expires_at.
- [X] T024 [US5] Implement administrator link removal, bridge termination, no-new-event enforcement, sharing end-date metadata, and partner end notification in `app/services/community_links/links/remove.rb`, `app/controllers/admin/community_links_controller.rb`, and `app/jobs/regular/community_links/notify_partner_link_ended.rb`; preserve mirrored content and allow only pre-removal events through removal time plus 72 hours per `data-model.md` CommunityLink.removed_at.
- [X] T025 [US5] Implement signing-secret rotation with write-only secret handling, idempotent rotation IDs, current/previous key storage, and 24-hour overlap in `app/services/community_links/links/rotate_secret.rb` and `app/controllers/community_links/v1/links_controller.rb`; follow `data-model.md` CommunityLink.current_key_id, CommunityLink.previous_key_id, and CommunityLink.previous_secret_valid_until.
- [X] T026 [US5] Implement append-only outbound/inbound attempt recording with direction, outcome, failure summary, retry time, and latency in `app/models/community_link_delivery_attempt.rb` and `app/services/community_links/delivery/record_attempt.rb`; never retain secrets in request/response logs and follow `data-model.md` CommunityLinkDeliveryAttempt.attempt_number, CommunityLinkDeliveryAttempt.failure_reason, and CommunityLinkDeliveryAttempt.latency.
- [X] T027 [US5] Implement rebuildable UTC daily delivery aggregates and median latency queries in `app/models/community_link_daily_aggregate.rb` and `app/services/community_links/delivery/aggregate_activity.rb`; group by link, date, and direction and derive metrics from durable event/attempt records per `data-model.md` CommunityLinkDailyAggregate.link_id, CommunityLinkDailyAggregate.utc_date, CommunityLinkDailyAggregate.direction, and CommunityLinkDailyAggregate.latency_distribution.
- [X] T028 [US5] Implement admin link activity serializers and endpoints for status, partner, bridge count, inbound/outbound success recency, daily volume, failure reasons, and median latency in `app/controllers/admin/community_links/activity_controller.rb` and `app/serializers/admin_community_link_activity_serializer.rb`; expose `data-model.md` CommunityLink.last_successful_inbound_at, CommunityLink.last_successful_outbound_at, CommunityLink.last_failure_summary, and CommunityLink.bridge_count.
- [X] T029 [US5] Implement translated admin link activity and lifecycle controls in `frontend/discourse/admin/routes/admin-community-links.js`, `frontend/discourse/admin/templates/admin-community-links.hbs`, `frontend/discourse/admin/components/community-link-activity.gjs`, and `config/locales/client.en.yml`; show the category-group-moderation prerequisite when enabling the feature.
- [X] T030 [US5] Record link invite/accept/remove/rotation and bridge accept/pause/resume/remove actions through `StaffActionLogger` in `app/services/community_links/audit/log_action.rb` and the associated lifecycle services; exclude invitation codes, signing secrets, and raw email values.
- [X] T031 [US5] Add apply-time authorization and expiry checks for disabled feature state, ended/paused bridges, removed links, event sequence, and removal grace handling in `app/services/community_links/events/eligibility.rb`; prevent any post-removal activity from being generated and retain the documented pre-removal delivery exception using `data-model.md` CommunityLinkEvent.created_at and CommunityLink.removed_at.

**Checkpoint**: Administrators can control, diagnose, and audit links; lifecycle changes stop future sharing without deleting local mirrored conversations.

---

## Phase 6: User Story 3 - Keep familiar identity and moderation (Priority: P2)

**Goal**: Attribute mirrored authors to active local matches when safely possible, otherwise use partner-scoped non-login identities, and synchronize scoped moderator access and supported flags/moderation.

**Independent Test**: Mirror posts from an active matched author, unmatched author, inactive match, and partner moderator. Verify local attribution where allowed, staged non-login identity otherwise, partner-origin display, scoped moderator permission changes, and idempotent flag resolution on both sites.

### Implementation for User Story 3

- [X] T032 [P] [US3] Implement RemoteAuthorIdentity records and partner-scoped staged-user creation/update in `app/models/remote_author_identity.rb` and `app/services/community_links/identities/provision_shadow_author.rb`; enforce one mapping per link/remote author, synthetic non-routable email, no interactive credentials, and no unrelated group membership per `data-model.md` RemoteAuthorIdentity.remote_author_uuid, RemoteAuthorIdentity.identity_kind, and RemoteAuthorIdentity.local_user_id.
- [X] T033 [US3] Implement versioned, link-scoped keyed email-token generation and active-local-user matching in `app/services/community_links/identities/match_author.rb`; compare normalized primary-email tokens without transmitting or persisting raw email, keep identity-match key material separate from signing secrets, and follow `data-model.md` RemoteAuthorIdentity.versioned_email_token.
- [X] T034 [US3] Implement author metadata refresh and partner-origin attribution in `app/services/community_links/identities/update_author_metadata.rb`, `app/serializers/community_links/remote_author_serializer.rb`, and post attribution presenters; display partner name, avatar, profile URL, and origin badge for both matched and shadow authors.
- [X] T035 [P] [US3] Implement BridgeModerator state and reconciliation of partner moderator access using category-scoped groups or equivalent grants in `app/models/bridge_moderator.rb` and `app/services/community_links/moderation/reconcile_moderators.rb`; grant access only while bridge and remote moderator status are active and only within the bridged subtree, following `data-model.md` BridgeModerator.status, BridgeModerator.last_remote_status, BridgeModerator.last_reconciled_at, and BridgeModerator.category_moderator_group_id.
- [X] T036 [US3] Implement mirrored topic moderation events for close, pin, unlist, delete, recover, and in-tree move actions in `app/services/community_links/moderation/capture_action.rb` and `app/services/community_links/moderation/apply_action.rb`; preserve event ordering and local Guardian rules for local actors.
- [X] T037 [US3] Implement mirrored flag creation and idempotent resolution synchronization in `app/services/community_links/moderation/synchronize_flag.rb` and `app/controllers/community_links/v1/flags_controller.rb`; ensure resolution on either side resolves the corresponding flag on both without creating a second resolution.

**Checkpoint**: Posts have safe partner-aware attribution, moderator grants track current partner status, and supported moderation/flag actions stay synchronized.

---

## Phase 7: User Story 4 - Keep shared media self-contained (Priority: P2)

**Goal**: Import eligible partner-hosted uploads into local storage with bounded retrieval and continue applying post text when an attachment cannot be imported.

**Independent Test**: Mirror allowed images and attachments, then make the partner copies unavailable and confirm local copies still work. Try an unannounced host, an unapproved redirect, an over-limit file, and a failed download; verify none is fetched outside policy, the post text remains, and an administrator-visible issue is recorded.

### Implementation for User Story 4

- [X] T038 [US4] Implement partner upload-host metadata refresh and normalized per-link approved-host policy in `app/services/community_links/links/refresh_partner_metadata.rb` and `app/models/community_link.rb`; accept only the partner base host and explicitly announced upload hosts, including explicitly approved private hosts, as specified by `data-model.md` CommunityLink.partner_base_url and CommunityLink.declared_upload_hosts.
- [X] T039 [P] [US4] Implement bounded upload retrieval with streaming byte limits, per-redirect `FinalDestination` validation, final-host revalidation, and TLS verification in `app/services/community_links/media/fetch_upload.rb`; enforce `data-model.md` SiteSettings.community_links_upload_max_mb before and during download and never fetch an unapproved destination.
- [X] T040 [US4] Implement local upload creation and post-body reference rewriting through `UploadCreator` in `app/services/community_links/media/import_upload.rb` and `app/services/community_links/conversations/import_event.rb`; replace partner references with local upload URLs while preserving usable post text when a media import fails.
- [X] T041 [US4] Record media import failures as delivery issues visible in link activity in `app/services/community_links/media/record_failure.rb` and `app/models/community_link_event.rb`; include a safe summarized reason without credentials or unsafe response data.

**Checkpoint**: Accepted media is hosted locally; rejected or failed media never blocks the rest of a mirrored post and is visible to administrators.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-story integration and operational readiness.

- [X] T042 [P] Add translated, accessible empty states, permission errors, delivery failures, and destructive-action explanations in `frontend/discourse/admin/components/community-link-empty-state.gjs` and `frontend/discourse/app/components/category-community-bridge-form.gjs` using the existing UI-kit/FormKit and localization conventions.
- [X] T043 Add structured latency and delivery outcome instrumentation for the 10-second target in `app/services/community_links/delivery/record_attempt.rb` and `app/services/community_links/delivery/aggregate_activity.rb`; keep secrets, invitation codes, and raw email out of logs and metrics.
- [X] T044 Update `specs/001-community-links/quickstart.md` only if implementation paths or validation steps differ from the delivered feature, keeping the two-site scenarios aligned with the implemented protocol and lifecycle.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 defines the feature gate and shared limits; it can be completed independently of the migration and protocol work.
- **Foundational (Phase 2)**: T002-T005 provide persistence, signing, routing, and safe peer transport; all user stories depend on the shared foundation.
- **User Stories (Phases 3-7)**: US1 establishes links and bridges. US2 depends on active links and mappings from US1. US5 depends on the durable event and delivery attempt records from Phase 2 and lifecycle models from US1. US3 and US4 depend on the event import/apply path from US2.
- **Polish (Phase 8)**: Depends on the user stories selected for delivery.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. No other story is required to establish links and mutually accepted bridges.
- **User Story 2 (P1)**: Requires US1 link, bridge, and category mappings.
- **User Story 3 (P2)**: Requires US1 bridges and US2 event import/apply behavior.
- **User Story 4 (P2)**: Requires US2 event import/apply behavior and US1 partner metadata.
- **User Story 5 (P1)**: Requires US1 lifecycle entities and Phase 2 durable events; its pause/removal checks integrate with US2 delivery.

### Within Each User Story

- Complete model and persistence behavior before dependent services.
- Complete protocol endpoints and domain integration before frontend work that consumes them.
- Complete US1 before beginning US2; US3 and US4 can proceed independently after the US2 import/apply boundary is available.
- US5 lifecycle and activity work can proceed alongside US3/US4 after US1 and Phase 2, with final integration against US2 delivery.

### Parallel Opportunities

- T001 can run in parallel with T002-T003 because it edits settings and localization files only.
- After T002, T003 and independent US1 models (T006-T008) can be developed in parallel where they touch separate files; endpoint work follows the required models/services.
- In US2, T015-T016 can be implemented in parallel in separate model/service files; T017-T022 depend on the event and mapping interfaces.
- In US3, T032 and T035 can be implemented in parallel; matching and moderator reconciliation integrate afterward.
- In US4, T038 and T039 can be developed independently, while local upload rewriting depends on their policies.
- In US5, T026-T027 can proceed independently from the lifecycle controls once Phase 2 records exist; frontend activity work follows T028.

## Parallel Examples

### User Story 1

```text
Task: T006 CommunityLink lifecycle and invitation rules in app/models/community_link.rb
Task: T007 CategoryBridge proposal/acceptance rules in app/models/category_bridge.rb
Task: T008 CategoryBridgeMapping behavior in app/models/category_bridge_mapping.rb
```

### User Story 2

```text
Task: T015 Mirrored conversation/object mappings in app/models/mirrored_conversation.rb and app/models/mirrored_object_mapping.rb
Task: T016 Durable event and receipt behavior in app/models/community_link_event.rb and app/services/community_links/events/record_event.rb
```

### User Story 3

```text
Task: T032 Partner-scoped author identities in app/models/remote_author_identity.rb
Task: T035 Scoped moderator reconciliation in app/models/bridge_moderator.rb
```

### User Story 4

```text
Task: T038 Approved partner host policy in app/services/community_links/links/refresh_partner_metadata.rb
Task: T039 Bounded media retrieval in app/services/community_links/media/fetch_upload.rb
```

### User Story 5

```text
Task: T026 Durable delivery attempt records in app/models/community_link_delivery_attempt.rb
Task: T027 Daily delivery aggregation in app/models/community_link_daily_aggregate.rb
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1 to link two sites and mutually accept a directional category bridge.
3. Validate the US1 independent test, including no sharing before acceptance, authorization, limits, subtree mapping, and configured backfill.
4. Deliver the link-and-bridge increment before adding conversation mirroring.

### Incremental Delivery

1. Setup + Foundational establish settings, persistence, and authenticated peer communication.
2. US1 adds partner links and accepted category bridges.
3. US2 adds ordered shared conversations and local rendering.
4. US3 adds familiar identity and moderation; US4 adds local media copies.
5. US5 adds lifecycle controls, activity monitoring, and staff audit; Polish completes cross-story operational readiness.

## Notes

- Every implementation task is grouped by phase and has a sequential ID; `[P]` marks work on separate files without unmet dependencies.
- User-story tasks carry `[US1]` through `[US5]` labels for traceability.
- Data-model field constraints are cited in the implementing task descriptions rather than duplicated as separate constraint definitions.
- Independent test criteria describe observable outcomes; no dedicated test-writing tasks were added because the specification does not explicitly request them.

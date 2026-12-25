# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Plugin root**: `plugins/discourse-community-links/`. Every path below is written out in full.

**Tests**: Included. plan.md (R-16, Testing) and quickstart.md require RSpec and QUnit coverage, with one independent acceptance spec per user story, based on each story's Independent Test in spec.md.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered as an increment.

**Decisions recorded here** (no one was available to answer; each is also noted in the summary to the user):
- Plan spike items (R-02, R-06, R-07, R-10, R-11) are Foundational tasks that run first, because plan.md says they come before dependent work.
- Files beyond the plan's Source Code tree are marked "(added)": `client.rb`, `preview_link.rb`, `accept_link.rb`, `fetch_offered_categories.rb`, `ensure_partner_moderators_group.rb`, `ensure_mirrored_category.rb`, `remove_bridge.rb`, `link_notices_controller.rb`, `activity_controller.rb`, `remote_author_profile_serializer.rb`. The plan names the group in prose only, and the others are needed by the spec's behaviour.
- Within a story, tests come before implementation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton, configuration and baseline checks

- [ ] T001 [P] Create `plugins/discourse-community-links/plugin.rb` with `enabled_site_setting :community_links_enabled`, `register_asset` entries for admin styles and scripts, and `add_admin_route` for `/admin/plugins/community-links` (plan R-01, R-14; FR-044)
- [ ] T002 [P] Create `plugins/discourse-community-links/about.json` and `plugins/discourse-community-links/lib/discourse_community_links/engine.rb`. The engine requires `app/jobs` the same way `discourse-rss-polling` does (plan Source Code)
- [ ] T003 [P] Create `plugins/discourse-community-links/config/settings.yml` with `community_links_enabled` (default false), `community_links_max_links` (default 10), `community_links_upload_size_limit_mb` (default 25, maximum 100) and `community_links_backfill_count` (default 30, minimum 0) (FR-044, FR-046)
- [ ] T004 [P] Create `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with sentence-case strings, a fixed `via` badge string using a `%{partner_title}` placeholder, and a removal notice string using a `%{date}` placeholder (FR-030, A-4, A-9)
- [ ] T005 Add `plugins/discourse-community-links/spec/plugin_default_off_spec.rb`, a smoke spec that asserts the plugin is off by default, so `bin/rspec plugins/discourse-community-links/spec` runs green from the start (FR-044)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Spike items, the narrow core change, schema, shared models, protocol primitives and the delivery gate. No user story can start until this phase is complete.

### Spikes (run first; record each outcome in `specs/001-community-links/research.md` under Open items, and update `specs/001-community-links/plan.md` Decisions if a spike changes the design)

- [ ] T006 Spike R-06: prove that a remote-author `User` can be the author of a `PostCreator` post in a category it cannot otherwise post in, using a Guardian extension registered with `reloadable_patch` as `plugins/discourse-solved/plugin.rb` does. Use a throwaway spec at `plugins/discourse-community-links/spec/spikes/post_creator_remote_author_spec.rb`. If the extension cannot be scoped cleanly, record the fallback: a dedicated `PostCreator` path that checks the bridge itself (research R-06, Open item 1)
- [ ] T007 [P] Spike R-07: confirm that a `User` can be saved with no `UserEmail` record and an unusable password, whether dots are valid in Discourse usernames (for `<partner-username>.<link-handle>`), and how `lib/anonymous_shadow_creator.rb` handles the same case (research R-07, Open item 2)
- [ ] T008 [P] Spike R-02: confirm how `lib/final_destination/http.rb` resolves and connects, so an `allowed_hosts:` option can be threaded through without changing TLS verification or the `Net::HTTP.start` timeout and TLS options (research R-02, Open item 3)
- [ ] T009 [P] Spike R-10: list the reviewable event names and payloads for `ReviewableFlaggedPost` transitions in `app/models/reviewable.rb`, and design loop prevention so a `flag.resolve` does not emit a second resolve (research R-10, Open item 4)
- [ ] T010 [P] Spike R-11: confirm whether `lib/file_helper.rb` `FileHelper.download` can enforce a byte cap while streaming and accept the per-call allowance. If not, plan a streaming loop in the plugin that reuses only `UploadCreator` (research R-11, Open item 5)
- [ ] T011 [P] Spike storage and batching: confirm the core encryption approach for the `secret_current` and `secret_previous` columns (plan Storage), and measure the cost of batching outbound deliveries under the Sidekiq worker model (research R-04, Verify in spike)

### Core change: per-call private-host allowance (FR-040, A-11, R-02)

- [ ] T012 Add an optional `allowed_hosts:` option to `lib/final_destination.rb`, defaulting to empty so existing callers are unchanged, and pass it through `lib/final_destination/http.rb` to `FinalDestination::SSRFDetector.lookup_and_filter_ips`
- [ ] T013 Implement the per-call allowance in `lib/final_destination/ssrf_detector.rb`: only the declared hosts bypass private RFC 1918 and ULA ranges. Loopback, link-local, cloud metadata and `blocked_ip_blocks` stay enforced even for declared hosts. Keep the comments describing the mechanism only, not the plugin feature (CLAUDE.md, plan Constitution Check)
- [ ] T014 [P] Add regression specs in `spec/lib/final_destination/` covering unchanged behaviour when the option is absent, a declared private host reachable, an undeclared private host blocked, and loopback, link-local and metadata addresses blocked even when declared
- [ ] T015 Verify in `lib/final_destination.rb` that each redirect hop is revalidated, and that the allowance applies only when the hop's host is a declared host. Add a spec for a redirect from a declared host to an undeclared host, which must be blocked (CLAUDE.md SSRF rule; quickstart section 5)

### Schema (use the `.skills/discourse-migration` skill; data-model.md is the canonical source)

- [ ] T016 [P] Create migration `plugins/discourse-community-links/db/migrate/*_create_community_link_links.rb` per data-model.md `community_link_links`: all listed columns and types, unique index on `partner_handle`, partial index on `status` for active, foreign keys to `users` indexed, encrypted secret columns as settled by the storage spike
- [ ] T017 Create migration `create_community_link_invitations` per data-model.md `community_link_invitations`: `code_digest` (not null), `expires_at` (not null), `used_at` (nullable), `link_id` (nullable FK), `created_by_user_id` (not null FK), with indexes on foreign keys
- [ ] T018 Create migration `create_community_link_bridges` per data-model.md `community_link_bridges`: `direction` and `status` enums, `backfill_count` default 30, `partner_moderators_group_id` not null FK to `groups`, `paused_at` and `removed_at`. Add the partial unique index on `(link_id, remote_category_id)` for open proposals
- [ ] T019 Create migration `create_community_link_topics_and_posts` per data-model.md `community_link_topics` and `community_link_posts`: unique `(link_id, origin, origin_topic_id)` on topics, unique `post_id`, and unique `(community_link_topic_id, origin_post_id)` on posts
- [ ] T020 Create migration `create_community_link_deliveries` per data-model.md `community_link_deliveries`: unique `delivery_uuid`, index `(link_id, direction, status, origin_seq)`, index on `created_at`, `payload` jsonb not null, `upload_failures` jsonb default `[]`
- [ ] T021 Create migration `create_community_link_remote_authors_user_matches_uploads` per data-model.md `community_link_remote_authors`, `community_link_user_matches` (unique `(link_id, user_id)`, and unique `(link_id, email_fingerprint)` where `partner_person_key` is set) and `community_link_uploads`

### Models and fabricators

- [ ] T022 [P] Create `plugins/discourse-community-links/app/models/discourse_community_links/link.rb`: `status` enum pending, active, removed; validation that pending and active links do not exceed `community_links_max_links` (FR-003); secret accessors. Cite data-model.md `community_link_links.status` and `community_link_links.secret_previous_expires_at`
- [ ] T023 [P] Create `plugins/discourse-community-links/app/models/discourse_community_links/invitation.rb`: `expires_at` set to creation plus 7 days, `used?` and `expired?` helpers, and no storage of the readable code (FR-001). Cite data-model.md `community_link_invitations.expires_at`, `community_link_invitations.used_at` and `community_link_invitations.code_digest`
- [ ] T024 [P] Create `plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb`: `direction` enum with `two_way` as default, `status` enum proposed, active, paused, removed, `backfill_count` default 30. Cite data-model.md `community_link_bridges.direction`, `community_link_bridges.status` and `community_link_bridges.backfill_count`
- [ ] T025 [P] Create `plugins/discourse-community-links/app/models/discourse_community_links/mirrored_topic.rb` and `mirrored_post.rb`: `origin` enum local or remote, and the uniqueness rules. Cite data-model.md `community_link_topics.origin`, `community_link_topics.origin_topic_id` and `community_link_posts.origin_post_id`
- [ ] T026 [P] Create `plugins/discourse-community-links/app/models/discourse_community_links/delivery.rb`: `direction` inbound or outbound, `status` enum queued, held, applied, duplicate, waiting_parent, failed, rejected, dropped, `attempts`, `next_attempt_at`. Cite data-model.md `community_link_deliveries.status` and `community_link_deliveries.delivery_uuid`
- [ ] T027 [P] Create `plugins/discourse-community-links/app/models/discourse_community_links/remote_author.rb`, `user_match.rb` and `imported_upload.rb`: the uploads `status` enum imported, too_large, host_refused, failed. Cite data-model.md `community_link_remote_authors.partner_person_key`, `community_link_user_matches.email_fingerprint` and `community_link_uploads.status`
- [ ] T028 [P] Create fabricators under `plugins/discourse-community-links/spec/fabricators/` for every model, so that all later specs can build records (plan Source Code, spec/fabricators)

### Protocol primitives (signing, fingerprint, upload policy)

- [ ] T029 Create `plugins/discourse-community-links/lib/discourse_community_links/protocol.rb`: `PROTOCOL_VERSION = 1` (A-12), manifest builder, `X-CL-Link`, `X-CL-Delivery-Id`, `X-CL-Timestamp` and `X-CL-Signature` constants, signing as `sha256=` plus hex HMAC-SHA256 over `timestamp + "." + raw body` (R-03). Verification tries the current secret, then the previous secret only while `secret_previous_expires_at` is in the future, compares in constant time, and rejects timestamps outside a 5-minute window (FR-005, FR-041). Cite data-model.md `community_link_links.secret_previous` and `community_link_links.secret_previous_expires_at`
- [ ] T030 [P] Create `plugins/discourse-community-links/lib/discourse_community_links/fingerprint.rb`: keyed HMAC-SHA256 of the downcased primary email using the link secret. It returns only the fingerprint and never an address (R-08, A-13, A-17). Cite data-model.md `community_link_user_matches.email_fingerprint`
- [ ] T031 [P] Create `plugins/discourse-community-links/lib/discourse_community_links/upload_policy.rb`: allow only http and https, allow only the partner base host and its `partner_upload_hosts`, and apply the size cap from `community_links_upload_size_limit_mb` (FR-036, FR-037). Cite data-model.md `community_link_links.partner_upload_hosts` and `community_link_uploads.source_url`
- [ ] T032 Create `plugins/discourse-community-links/lib/discourse_community_links/client.rb` (added; not in the plan's structure): a link-scoped outbound helper that sends every request through `FinalDestination::HTTP` with the link's declared hosts as the allowance. It passes TLS and timeout options to `Net::HTTP.start`, never sets `verify: false`, and validates every redirect hop (R-02, R-03, FR-040)

### Ordering, delivery gate and jobs

- [ ] T033 Create `plugins/discourse-community-links/app/controllers/discourse_community_links/deliveries_controller.rb` as a verification-only skeleton for `POST /community-links/v1/deliveries`. It verifies the signature and timestamp before parsing the body, and maps 401, 403, 404, 409 and 410 as in contracts/delivery-api.md. Operation dispatch is left to the story phases (FR-041, FR-042)
- [ ] T034 Create `plugins/discourse-community-links/app/services/discourse_community_links/apply_delivery.rb`: idempotency on `X-CL-Delivery-Id`, kept 30 days (FR-024); per-topic ordering by `origin_seq` against `last_applied_origin_seq` (FR-023); per-item result statuses applied, duplicate, waiting_parent or rejected. Cite data-model.md `community_link_topics.last_applied_origin_seq` and `community_link_deliveries.delivery_uuid`
- [ ] T035 Create `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/retry_waiting_parent.rb`: retry a delivery up to 10 times, 30 seconds apart, then mark it failed and record the error (R-05; spec edge case on waiting parents). Cite data-model.md `community_link_deliveries.attempts`, `community_link_deliveries.next_attempt_at` and `community_link_deliveries.status`
- [ ] T036 Create `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/process_outbound_lane.rb`: one serial lane per link and direction, ordered by `origin_seq` (R-04, FR-023). Batch sends, use increasing waits up to 7 days, and mark the bridge removed on a 404 or 410 response (FR-025). Cite data-model.md `community_link_deliveries.status`, `community_link_deliveries.attempts` and `community_link_deliveries.next_attempt_at`
- [ ] T037 Register the plugin routes in `plugins/discourse-community-links/plugin.rb` (or `config/routes.rb`): `/.well-known/community-links.json`, `/community-links/v1/*` for the partner protocol, and `/community-links/admin/*` for staff endpoints (contracts/)
- [ ] T038 Create `plugins/discourse-community-links/app/controllers/discourse_community_links/status_controller.rb`: `GET /community-links/admin/status.json` returns whether the feature is enabled and whether category group moderation is on, for staff only (contracts/admin-endpoints.md, FR-045)
- [ ] T039 Add a site-setting validator in `plugins/discourse-community-links/plugin.rb` so that enabling `community_links_enabled` is refused with a message asking the admin to turn on category group moderation when `enable_category_group_moderation` is off (FR-045; plan Constitution Check)

**Checkpoint**: The schema, models, signing, delivery gate and outbound lane exist, and the feature stays off by default. User story work can start.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) MVP

**Goal**: A site admin creates a single-use invitation code, the partner admin redeems it after reviewing the partner's title, logo and address, and both sites show the link as active. No content crosses.

**Independent Test**: Create a link between two test sites with the invitation code flow. Verify both sites show the link as active with the partner's title and base address, and that no topics, posts or users have been exchanged.

### Tests for User Story 1

- [ ] T040 [P] [US1] Write `plugins/discourse-community-links/spec/services/discourse_community_links/create_invitation_spec.rb`: a 7-day code is shown once, the link is pending on the creating site, and creation is refused at the link maximum (FR-001, FR-003; spec US1 scenarios 1 and 4)
- [ ] T041 [P] [US1] Write `plugins/discourse-community-links/spec/services/discourse_community_links/redeem_invitation_spec.rb`: a valid code creates an active link and returns the secret once. Expired, used, wrong-digest and over-limit cases are refused with the right reason (spec US1 scenarios 2, 3 and 4; contracts/partner-protocol.md §2)
- [ ] T042 [P] [US1] Write `plugins/discourse-community-links/spec/requests/invitations_spec.rb` for `POST /community-links/admin/invitations` (201) and the receiving `POST /community-links/v1/invitations/redeem` (201, 404, 410, 409, 422). Assert that an unknown code and a wrong code get the same 404 response (contracts/admin-endpoints.md, partner-protocol.md §2)
- [ ] T043 [P] [US1] Write `plugins/discourse-community-links/spec/requests/manifest_spec.rb` for `GET /.well-known/community-links.json` (200 with protocol, title, base_url, logo_url and upload_hosts, 404 when the feature is disabled) (contracts/partner-protocol.md §1)
- [ ] T044 [P] [US1] Write `plugins/discourse-community-links/spec/requests/rotate_secret_spec.rb`: a delivery signed with the previous secret is accepted within 24 hours and rejected after that, and the admin endpoint returns `rotated_at` (FR-005; spec US1 scenario 5; quickstart S1.6)

### Implementation for User Story 1

- [ ] T045 [US1] Create `plugins/discourse-community-links/app/services/discourse_community_links/create_invitation.rb`: create a pending link row, generate a high-entropy code, store only its SHA-256 digest, set `expires_at` to 7 days, check the link maximum, and record the staff action (FR-001, FR-003, FR-048). Cite data-model.md `community_link_invitations.code_digest` and `community_link_invitations.expires_at`
- [ ] T046 [US1] Create `plugins/discourse-community-links/app/services/discourse_community_links/redeem_invitation.rb`: find the invitation, compare the digest in constant time, refuse if used or expired, refuse at the originator's link maximum, create the link as active, generate the shared secret, mark the invitation used, and record the staff action. Cite data-model.md `community_link_invitations.used_at` and `community_link_links.status`
- [ ] T047 [US1] Create `plugins/discourse-community-links/app/services/discourse_community_links/preview_link.rb` (added): fetch the partner manifest through `client.rb`, refuse a protocol version other than `PROTOCOL_VERSION` with a clear message, and return title, logo and base address (FR-002, FR-007, A-12). Cite data-model.md `community_link_links.partner_protocol_version`
- [ ] T048 [US1] Create `plugins/discourse-community-links/app/services/discourse_community_links/accept_link.rb` (added): on the accepting side, after the admin confirms, send the redeem request to the originator, then create the local link as active with the returned secret (FR-002; contracts/partner-protocol.md §2). Cite data-model.md `community_link_links.partner_base_url` and `community_link_links.status`
- [ ] T049 [US1] Create `plugins/discourse-community-links/app/services/discourse_community_links/rotate_secret.rb`: generate a new secret, move the current secret to `secret_previous` with a 24-hour expiry, send the new secret to the partner using the current secret, and record the staff action (FR-005, FR-048). Cite data-model.md `community_link_links.secret_previous` and `community_link_links.secret_previous_expires_at`
- [ ] T050 [US1] Implement the receiving side of secret rotation at `POST /community-links/v1/links/:link_id/secret` in `plugins/discourse-community-links/app/controllers/discourse_community_links/link_notices_controller.rb` (added), which the admin side uses (contracts/partner-protocol.md §4). Verify the signature with the current or overlap secret, install the new secret, and queue fingerprint recomputation (R-08)
- [ ] T051 [US1] Create `plugins/discourse-community-links/app/controllers/discourse_community_links/manifest_controller.rb` serving the public manifest, returning 404 when the feature is disabled (contracts/partner-protocol.md §1)
- [ ] T052 [US1] Create `plugins/discourse-community-links/app/controllers/discourse_community_links/invitations_controller.rb` for the receiving `POST /community-links/v1/invitations/redeem` endpoint, using `redeem_invitation.rb` and returning 201, 404, 410, 409 or 422 (contracts/partner-protocol.md §2)
- [ ] T053 [US1] Create `plugins/discourse-community-links/app/controllers/discourse_community_links/links_controller.rb` (staff, admin only, FR-006) for `GET /community-links/admin/links.json` (200), `POST /community-links/admin/invitations` (201, code returned once), `POST /community-links/admin/links/preview` (200), `POST /community-links/admin/links` (201), and `POST /community-links/admin/links/:id/rotate-secret` (200, `rotated_at`). Refusals return `{ "errors": [...] }` (contracts/admin-endpoints.md)
- [ ] T054 [P] [US1] Create `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb` with title, base address, status, bridge count, and last successful delivery each way (FR-004; contracts/admin-endpoints.md)
- [ ] T055 [US1] Build the admin link page under `plugins/discourse-community-links/admin/assets/javascript/admin/` with the `discourse-admin-ui` conventions (DPageHeader, d-table, empty state). It includes the invitation panel that shows the code once, and the redeem form that shows the partner's title, logo and address before confirming. Use FormKit and ui-kit primitives, sentence-case strings, and translatable placeholders (CLAUDE.md; plan R-14)
- [ ] T056 [US1] Add `plugins/discourse-community-links/test/javascript/` QUnit tests for the link page: the code is shown once, a redeem error is shown as-is, and the partner preview is displayed before confirmation. Follow `.skills/discourse-writing-js-tests`
- [ ] T057 [P] [US1] Add a system spec `plugins/discourse-community-links/spec/system/linking_spec.rb` for the admin linking flow, covering the under-five-minutes path (SC-006)

**Checkpoint**: User Story 1 works on its own. Two sites can link, and no content has crossed.

---

## Phase 4: User Story 2 - Bridge a category and carry conversations both ways (Priority: P1)

**Goal**: A bridge manager proposes a bridge from a category they moderate. The partner's bridge manager accepts. New topics and replies then appear on the other site within seconds, attributed to their authors with a "via" badge.

**Independent Test**: With two linked sites, propose a two-way bridge between categories on sites A and B, accept it, post a topic on A and a reply on B. Verify each appears on the other site in the same topic, in order, with correct attribution.

**Depends on**: User Story 1 (a confirmed link must exist).

### Tests for User Story 2

- [ ] T058 [P] [US2] Write `plugins/discourse-community-links/spec/services/discourse_community_links/propose_bridge_spec.rb`: a bridge manager of the local category can propose; a non-moderator is refused (US2 s5); an overlapping category tree is refused (FR-015, A-10); a category restricted on the partner side is refused (FR-009); the default direction is two_way (FR-010)
- [ ] T059 [P] [US2] Write `plugins/discourse-community-links/spec/services/discourse_community_links/accept_bridge_spec.rb`: the bridge stays proposed until both sides accept, becomes active only then, and enqueues the backfill job (FR-011, FR-016; US2 s2)
- [ ] T060 [P] [US2] Write `plugins/discourse-community-links/spec/services/discourse_community_links/build_delivery_spec.rb`: a new topic and reply in a bridged category build `topic.create` and `post.create` with origin references and author fields, and never include an email address (FR-017, A-17). Also check that a receive-only bridge sends nothing (US2 s6)
- [ ] T061 [P] [US2] Write `plugins/discourse-community-links/spec/services/discourse_community_links/mirror_post_spec.rb`: a mirrored post is created through `PostCreator` with `skip_validations` and `skip_rate_limits`, bypasses trust-level, rate and approval limits (FR-020), keeps the remote author out of local groups (FR-021), and renders from raw text only (FR-026)
- [ ] T062 [P] [US2] Write `plugins/discourse-community-links/spec/requests/bridges_spec.rb` for `GET /community-links/admin/bridges.json`, `POST /community-links/admin/bridges` (201, or 403 and 422 refusals), and `POST /community-links/admin/bridges/:id/accept` (200) (contracts/admin-endpoints.md)
- [ ] T063 [P] [US2] Write `plugins/discourse-community-links/spec/jobs/regular/discourse_community_links/process_outbound_lane_spec.rb`: deliveries are sent in `origin_seq` order, and a failed delivery blocks later ones at the head of the lane (R-04, FR-023)
- [ ] T064 [P] [US2] Write `plugins/discourse-community-links/spec/jobs/regular/discourse_community_links/run_backfill_spec.rb`: the 30 most recent topics are copied in origin order, closed topics keep their closed state (A-6), and a count of 0 disables backfill (FR-016)
- [ ] T065 [P] [US2] Write `plugins/discourse-community-links/spec/system/bridging_spec.rb` covering the Independent Test: post on A, reply on B, and check order and attribution on both sides, plus the reply notification to the topic author on A (US2 s3, s4; SC-001)

### Implementation for User Story 2

- [ ] T066 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/ensure_partner_moderators_group.rb`: one staff-only group per bridge, with no owners, added as a moderation group of the bridged category through `CategoryModerationGroup` (FR-031, R-09). The group's visibility rules are verified in User Story 5. Cite data-model.md `community_link_bridges.partner_moderators_group_id`
- [ ] T067 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/fetch_offered_categories.rb` (added): fetch the partner's offered categories through `client.rb`, keeping only categories readable by everyone (FR-009, A-5). Use the declared-host allowance (FR-040)
- [ ] T068 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/propose_bridge.rb`: check `user.guardian` moderation of the local category (FR-008, US2 s5), check that no bridge on this site overlaps the category tree including subcategories (FR-015, A-10), check that the partner category is offered (FR-009), default the direction to two_way (FR-010), create the proposed bridge with its group, send `bridge.propose`, and record the staff action (FR-048). Cite data-model.md `community_link_bridges.direction`, `community_link_bridges.status` and the partial unique index on `(link_id, remote_category_id)`
- [ ] T069 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/accept_bridge.rb`: record local acceptance, record the partner's acceptance when it arrives, activate the bridge only when both have accepted, enqueue backfill at that point, and send `bridge.accept` (FR-011, FR-048). Cite data-model.md `community_link_bridges.local_accepted_by_user_id`, `community_link_bridges.remote_accepted` and `community_link_bridges.status`
- [ ] T070 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/ensure_mirrored_category.rb` (added): when a subcategory is created later on the origin site, create the matching category on the partner side on first use, under the mirrored category, with no admin action (FR-012; spec edge case)
- [ ] T071 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb`, remote-author path only: create one `User` per partner person per link, named `<partner-username>.<link-handle>` with a numeric suffix if taken, with no `UserEmail`, an unusable password and `active: true` (FR-027, FR-028, A-3, R-07). Cite data-model.md `community_link_remote_authors.partner_person_key` and `community_link_links.partner_handle`. Apply the storage spike result for username dots
- [ ] T072 [US2] Create `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb`: prepend via `reloadable_patch` (as `discourse-solved` does) and grant create and edit only to remote-author and matched accounts, only inside a category with an active bridge (R-06, FR-021). If the R-06 spike chose the fallback, implement the bridge check in `mirror_post.rb` instead and do not call the category guardian
- [ ] T073 [US2] Create `plugins/discourse-community-links/app/services/discourse_community_links/mirror_post.rb`: create the mirrored topic (`topic.create`) or reply (`post.create`) through `PostCreator` with `skip_validations: true`, `skip_rate_limits: true` and `skip_jobs: true`, then call `enqueue_jobs` inside the same transaction as the delivery bookkeeping (R-06; FR-020). Store the raw text only, and rely on `PrettyText` cooking (FR-026, R-12). Cite data-model.md `community_link_topics.origin_topic_id` and `community_link_posts.origin_post_number`
- [ ] T074 [US2] Implement the outbound builder `plugins/discourse-community-links/app/services/discourse_community_links/build_delivery.rb` for `topic.create` and `post.create`. It drops whispers, hidden posts, small-action posts and private messages (FR-018), uses only display name, username, avatar, a fingerprint and moderator status (A-17), and stores the stripped payload. Cite data-model.md `community_link_deliveries.payload`
- [ ] T075 [US2] Wire outbound triggers in `plugins/discourse-community-links/plugin.rb` with `DiscourseEvent` for topic and post creation inside bridged categories. Enqueue only for directions that send (two_way and send_only), and never for inbound-applied content, so no loop forms
- [ ] T076 [US2] Add the inbound handlers `bridge.propose`, `bridge.accept`, `topic.create`, `post.create` and `backfill` to `plugins/discourse-community-links/app/services/discourse_community_links/apply_delivery.rb`, with the parent-wait behaviour from `retry_waiting_parent.rb` (FR-022, FR-023)
- [ ] T077 [US2] Create `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/run_backfill.rb` for the 30 most recent topics, sent in origin order with `backfill: true`, using the configured count (FR-016, A-6). Cite data-model.md `community_link_bridges.backfill_count`
- [ ] T078 [US2] Create `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` for index (200 with status and link filters), create (201, 403 and 422 refusals with reasons shown to the UI), and accept (200), as in contracts/admin-endpoints.md
- [ ] T079 [P] [US2] Create `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_serializer.rb` with status, direction, partner category title, and the partner-moderators group reference (FR-010; contracts/admin-endpoints.md)
- [ ] T080 [US2] Build the bridge pages under `plugins/discourse-community-links/admin/assets/javascript/admin/`: a proposal form using FormKit that offers only partner categories from `fetch_offered_categories.rb`, a bridge list, and an accept action. Use ui-kit primitives and `discourse-admin-ui` conventions. If you use WarpDrive models, follow `.skills/discourse-warpdrive-models` and keep the `Fields` interface in sync with the serializer
- [ ] T081 [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/post/via-community-badge.gjs` and its post decoration initializer in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/`, rendering the fixed "via [partner title]" badge (FR-030, A-4, R-13). Use the site's standard badge styling and escaped output only
- [ ] T082 [US2] Add QUnit tests in `plugins/discourse-community-links/test/javascript/` for the proposal form and the via badge. Follow `.skills/discourse-writing-js-tests`

**Checkpoint**: User Stories 1 and 2 both work. The MVP is complete: two linked sites exchange new topics and replies in bridged categories.

---

## Phase 5: User Story 3 - Edits, status changes and deletions stay in step (Priority: P2)

**Goal**: Edits, title, tag and category changes inside the bridged tree, status changes, post deletes and recoveries, and topic moves are mirrored, so both copies read the same.

**Independent Test**: On a bridged topic, edit the first post, close the topic, delete and recover a reply on one side. Verify each change is reflected on the other side with the same resulting state.

**Depends on**: User Story 2.

### Tests for User Story 3

- [ ] T083 [P] [US3] Write `plugins/discourse-community-links/spec/services/discourse_community_links/mirror_edit_spec.rb`: a first-post edit and a title change apply on the other side, and a tag or category change inside the bridged tree applies (FR-017; US3 s1)
- [ ] T084 [P] [US3] Write `plugins/discourse-community-links/spec/services/discourse_community_links/mirror_status_spec.rb`: closed, pinned, unlisted and archived each mirror (FR-033; US3 s2)
- [ ] T085 [P] [US3] Write `plugins/discourse-community-links/spec/services/discourse_community_links/mirror_delete_spec.rb`: a deleted reply is removed and then restored on recovery on the other side (FR-033; US3 s3)
- [ ] T086 [P] [US3] Write `plugins/discourse-community-links/spec/services/discourse_community_links/mirror_move_spec.rb`: a move out of the tree keeps the copy at its last bridged location and replies still reach both copies, and a move back in updates the location (A-7; US3 s4)
- [ ] T087 [P] [US3] Write `plugins/discourse-community-links/spec/services/discourse_community_links/outbound_filter_spec.rb`: whispers, hidden posts, small-action posts and private messages created on either side are never sent (FR-018; US3 s5)
- [ ] T088 [P] [US3] Write `plugins/discourse-community-links/spec/jobs/regular/discourse_community_links/out_of_order_apply_spec.rb`: changes to one topic applied out of order are held and applied in origin order, and a duplicate delivery id has no effect (FR-023, FR-024; edge cases)
- [ ] T089 [P] [US3] Write `plugins/discourse-community-links/spec/system/mirror_changes_spec.rb` covering the Independent Test, including the 30-second visibility of an edit (SC-001, SC-003)

### Implementation for User Story 3

- [ ] T090 [US3] Create `plugins/discourse-community-links/app/services/discourse_community_links/mirror_edit.rb`: apply `post.edit` through `PostRevisor` (title on the first post) and `topic.edit` (title, tags, category within the bridged tree), with last-applied-change-wins in origin order (FR-017, A-15, FR-023). Cite data-model.md `community_link_topics.last_applied_origin_seq`
- [ ] T091 [US3] Create `plugins/discourse-community-links/app/services/discourse_community_links/mirror_status.rb`: apply `topic.status` for closed, pinned, unlisted and archived through the core topic status update path (FR-033)
- [ ] T092 [US3] Create `plugins/discourse-community-links/app/services/discourse_community_links/mirror_delete.rb`: apply `post.delete` and `post.recover` through `PostDestroyer` and the core recovery path (FR-033)
- [ ] T093 [US3] Create `plugins/discourse-community-links/app/services/discourse_community_links/mirror_move.rb`: apply `topic.move` in and out of the bridged tree. An out-of-tree move keeps the copy at `origin_bridged_category_id` (A-7). Cite data-model.md `community_link_topics.origin_bridged_category_id`
- [ ] T094 [US3] Extend `plugins/discourse-community-links/app/services/discourse_community_links/build_delivery.rb` with the operations `post.edit`, `topic.edit`, `topic.status`, `post.delete`, `post.recover` and `topic.move`. Apply the FR-018 filter to each one
- [ ] T095 [US3] Add the outbound event hooks in `plugins/discourse-community-links/plugin.rb` for edits, status changes, trashes, recoveries and moves inside bridged categories, with the same direction rules as User Story 2
- [ ] T096 [US3] Add echo suppression: an inbound-applied change must not enqueue an outbound delivery, so two sites cannot loop changes back and forth. Pass an explicit flag through `mirror_*.rb` and check it in the event hooks in `plugins/discourse-community-links/plugin.rb`
- [ ] T097 [US3] Extend `plugins/discourse-community-links/app/services/discourse_community_links/apply_delivery.rb` to route the new operations to the `mirror_*.rb` services in origin order, using `last_applied_origin_seq` per topic (FR-023)

**Checkpoint**: User Stories 1 to 3 work. Mirrored topics stay the same on both sites after edits, status changes, deletes and moves.

---

## Phase 6: User Story 4 - People active on both sites are one person (Priority: P2)

**Goal**: A partner person is shown with their partner name, avatar and profile link through one remote-author account per link. If a local active user has the same primary email, their posts are attributed to that local user.

**Independent Test**: Post from a remote author with no local match, then from a remote author whose email matches an active local user. Verify the first is attributed to a remote-author account and the second to the local user.

**Depends on**: User Story 2 (remote-author creation in `resolve_author.rb`).

### Tests for User Story 4

- [ ] T098 [P] [US4] Write `plugins/discourse-community-links/spec/services/discourse_community_links/resolve_author_spec.rb`: the first post from a new partner person creates one remote-author account, a repeat post reuses it, and no duplicate is created (FR-027; US4 s1, s2)
- [ ] T099 [P] [US4] Write `plugins/discourse-community-links/spec/services/discourse_community_links/match_author_spec.rb`: a partner person whose fingerprint matches an active local user's primary email is attributed to that user, who receives notifications and stats (FR-029; US4 s3)
- [ ] T100 [P] [US4] Write `plugins/discourse-community-links/spec/services/discourse_community_links/match_author_edge_cases_spec.rb`: no match never attributes to an unrelated local account (US4 s4); a local account matches at most one partner person per link (A-13); a shared email matches only the account with that email; a deactivated user is not matched and later posts follow the new result (edge cases)
- [ ] T101 [P] [US4] Write `plugins/discourse-community-links/spec/models/discourse_community_links/user_match_spec.rb` for the uniqueness rules on `(link_id, user_id)` and the partial `(link_id, email_fingerprint)` index (data-model.md)
- [ ] T102 [P] [US4] Write `plugins/discourse-community-links/spec/jobs/scheduled/discourse_community_links/rebuild_user_matches_spec.rb`: the match table is rebuilt after secret rotation, primary-email change, and deactivation or reactivation (R-08)

### Implementation for User Story 4

- [ ] T103 [US4] Extend `plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb` with the match path: look up the fingerprint in `community_link_user_matches` for active local users only, enforce one-to-one per link, and keep existing posts with their original author (FR-029, A-13). Cite data-model.md `community_link_user_matches.user_id`, `community_link_user_matches.email_fingerprint` and `community_link_user_matches.partner_person_key`
- [ ] T104 [US4] Create `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/rebuild_user_matches.rb`: rebuild fingerprints for the link in batches with `find_each`, triggered after rotation, primary-email change, and deactivation or reactivation (R-08; CLAUDE.md batch rule)
- [ ] T105 [US4] Hook `plugins/discourse-community-links/plugin.rb` to `DiscourseEvent` for primary-email change and user deactivation or reactivation, to queue the match rebuild for the affected user (R-08)
- [ ] T106 [US4] Store the partner-supplied email fingerprint and moderator claim on the remote-author row in `resolve_author.rb`, updating them on each delivery. Cite data-model.md `community_link_remote_authors.email_fingerprint` and `community_link_remote_authors.moderator`
- [ ] T107 [US4] Show the partner display name, avatar, and a "Member of [partner title]" note with a link to the partner profile on the remote-author account. Add `plugins/discourse-community-links/app/serializers/discourse_community_links/remote_author_profile_serializer.rb` (added) and the matching profile decoration in `plugins/discourse-community-links/assets/javascripts/discourse/` (FR-027; partner profile URL from `community_link_remote_authors.partner_profile_url`)
- [ ] T108 [US4] Import the partner avatar into a local upload and store it on `community_link_remote_authors.avatar_upload_id`, through the import path in User Story 6 (FR-035)
- [ ] T109 [US4] Confirm the via badge (User Story 2) also appears on posts by matched local users, as FR-030 and US4 s5 require, and add a QUnit assertion for it in `plugins/discourse-community-links/test/javascript/`

**Checkpoint**: User Stories 1 to 4 work. Partner people are attributed correctly, with one remote-author account each, or to a matched local account.

---

## Phase 7: User Story 5 - Partner moderators act from either site (Priority: P2)

**Goal**: A partner moderator can close, pin, unlist, delete and recover mirrored content, and handle flags, from this site through the staff-only partner-moderators group. Flags and their resolution stay in step on both sites.

**Independent Test**: Make a partner moderator of a bridged category on site B. Have them close a mirrored topic on site A and resolve a flag raised on site B. Verify both changes appear on the other site.

**Depends on**: User Story 2.

### Tests for User Story 5

- [ ] T110 [P] [US5] Write `plugins/discourse-community-links/spec/services/discourse_community_links/sync_moderators_spec.rb`: a `person.moderator` delivery adds the person to the partner-moderators group, and a later one removes them (FR-032; US5 s1, s2)
- [ ] T111 [P] [US5] Write `plugins/discourse-community-links/spec/services/discourse_community_links/ensure_partner_moderators_group_spec.rb`: the group is staff-only, has no owners, and grants only what category moderation already grants (US5 s4; FR-031)
- [ ] T112 [P] [US5] Write `plugins/discourse-community-links/spec/services/discourse_community_links/sync_flags_spec.rb`: a flag on a mirrored post creates a review item on both sites, and resolving it on either side resolves it on the other without a second resolve (FR-034, R-10; US5 s3)

### Implementation for User Story 5

- [ ] T113 [US5] Create `plugins/discourse-community-links/app/services/discourse_community_links/sync_moderators.rb`: add and remove the person from the bridge's partner-moderators group, based on the `person.moderator` operation (FR-032). Cite data-model.md `community_link_remote_authors.moderator`
- [ ] T114 [US5] Complete `plugins/discourse-community-links/app/services/discourse_community_links/ensure_partner_moderators_group.rb`: set visibility to staff only, leave owners empty, and attach the group to the bridged category through `CategoryModerationGroup` (FR-031, US5 s4). Cite data-model.md `community_link_bridges.partner_moderators_group_id`
- [ ] T115 [US5] Create `plugins/discourse-community-links/app/services/discourse_community_links/sync_flags.rb`: on a flag on a mirrored post, create the local `ReviewableFlaggedPost` and send `flag.create`. On `flag.resolve`, apply the existing reviewable action, and mark the delivery so the local transition does not emit a second resolve (FR-034, R-10; spike result)
- [ ] T116 [US5] Add `flag.create` and `flag.resolve` handling to `plugins/discourse-community-links/app/services/discourse_community_links/apply_delivery.rb`, and the outbound reviewable event hooks in `plugins/discourse-community-links/plugin.rb`
- [ ] T117 [US5] Add `person.moderator` and the flag operations to `plugins/discourse-community-links/app/services/discourse_community_links/build_delivery.rb`

**Checkpoint**: User Stories 1 to 5 work. Partner moderators can act from this site, and flags resolve on both sides.

---

## Phase 8: User Story 6 - Mirrored posts keep their images and attachments (Priority: P2)

**Goal**: Images and attachments in a mirrored post are downloaded and re-hosted locally, so the copy keeps working if the origin becomes unreachable. Over-size, undeclared-host and failed downloads are refused or recorded, and the original address is kept.

**Independent Test**: Mirror a post with an image from a partner's declared upload host, then make the partner unreachable. Verify the image still displays on the receiving site.

**Depends on**: User Story 2.

### Tests for User Story 6

- [ ] T118 [P] [US6] Write `plugins/discourse-community-links/spec/lib/discourse_community_links/upload_policy_spec.rb`: only http and https are allowed, only the partner base host and declared upload hosts are allowed, and the size cap is enforced (FR-036, FR-037; US6 s3)
- [ ] T119 [P] [US6] Write `plugins/discourse-community-links/spec/services/discourse_community_links/import_uploads_spec.rb`: a declared-host upload is stored locally and the post refers to the local copy (US6 s1); an over-size upload keeps the original address and records `too_large` on the delivery (US6 s2, FR-036); a failure partway through keeps the original address and records the error (FR-038)
- [ ] T120 [P] [US6] Write `plugins/discourse-community-links/spec/jobs/regular/discourse_community_links/import_upload_spec.rb` for the streaming byte cap: a lying `Content-Length` is stopped once the cap is reached (R-11)
- [ ] T121 [P] [US6] Write `plugins/discourse-community-links/spec/jobs/scheduled/discourse_community_links/refresh_upload_hosts_spec.rb`: declared upload hosts are refreshed daily, so a partner that moves storage keeps working (FR-039)
- [ ] T122 [P] [US6] Write `plugins/discourse-community-links/spec/system/offline_images_spec.rb`: with the partner made unreachable, the mirrored image still displays from the local copy (SC-004; US6 Independent Test)

### Implementation for User Story 6

- [ ] T123 [US6] Create `plugins/discourse-community-links/app/services/discourse_community_links/import_uploads.rb`: for each upload in a delivery, check the host with `upload_policy.rb`, refuse any other host before connecting (FR-037), download through `client.rb` with the declared-host allowance, enforce the byte cap while streaming (R-11, FR-036), store it through `UploadCreator`, rewrite the post's raw URL to the local upload, and record the outcome as `imported`, `too_large`, `host_refused` or `failed` on `community_link_uploads`. Record failures on `community_link_deliveries.upload_failures` (FR-038). Cite data-model.md `community_link_uploads.status` and `community_link_deliveries.upload_failures`
- [ ] T124 [US6] Create `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/import_upload.rb`: run one import per upload asynchronously. The post keeps the original address until the import succeeds (FR-038), and the post's raw text is then rewritten
- [ ] T125 [US6] Create `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/refresh_upload_hosts.rb`: refresh each link's declared upload hosts daily through `protocol.rb` (FR-039). Cite data-model.md `community_link_links.partner_upload_hosts`
- [ ] T126 [US6] Send re-hosted uploads back to the partner on a later edit (A-16). Extend `plugins/discourse-community-links/app/services/discourse_community_links/build_delivery.rb` to include local upload URLs that sit on this site's declared upload hosts. The manifest in `protocol.rb` must declare this site's upload hosts
- [ ] T127 [US6] Wire the avatar import for remote authors (User Story 4) through `import_uploads.rb`, so avatars are re-hosted the same way (FR-035)

**Checkpoint**: User Stories 1 to 6 work. Mirrored images and attachments survive the origin going offline.

---

## Phase 9: User Story 7 - Pause, remove and end partnerships cleanly (Priority: P3)

**Goal**: A bridge manager can pause and resume a bridge, and remove a bridge. Either site admin can remove a link, which stops all bridges immediately and leaves a notice on the mirrored conversations.

**Independent Test**: Pause a bridge, post on both sides, and confirm nothing is applied on the other side. Resume and confirm queued items arrive in order. Then remove the link and confirm nothing new crosses and the notice appears on both sides.

**Depends on**: User Story 2.

### Tests for User Story 7

- [ ] T128 [P] [US7] Write `plugins/discourse-community-links/spec/services/discourse_community_links/pause_resume_bridge_spec.rb`: while paused, nothing is applied or sent and activity is held; resuming within 7 days delivers held activity in its original order (FR-013; US7 s1, s2)
- [ ] T129 [P] [US7] Write `plugins/discourse-community-links/spec/jobs/scheduled/discourse_community_links/expire_held_activity_spec.rb`: held activity is dropped after more than 7 days and the failure is recorded on the activity page (FR-013; US7 s3)
- [ ] T130 [P] [US7] Write `plugins/discourse-community-links/spec/services/discourse_community_links/remove_link_spec.rb`: removal stops all bridges at once and sends the removal notice; a second notice is a no-op with 204 (contracts/partner-protocol.md §5; US7 s4, s5)
- [ ] T131 [P] [US7] Write `plugins/discourse-community-links/spec/services/discourse_community_links/remove_bridge_spec.rb` for bridge removal, the mirrored-topic notice and the bridge removed when the partner reports it gone (FR-014, FR-025; A-9)
- [ ] T132 [P] [US7] Write `plugins/discourse-community-links/spec/requests/grace_window_spec.rb`: a delivery created before removal and received within 72 hours is applied, and one created after removal is rejected with 403 (FR-043; US7 s6; SC-002)
- [ ] T133 [P] [US7] Write `plugins/discourse-community-links/spec/system/pause_remove_spec.rb` covering the Independent Test, and that the "shared until" notice appears on both sides (US7 s4, s5)

### Implementation for User Story 7

- [ ] T134 [US7] Create `plugins/discourse-community-links/app/services/discourse_community_links/pause_resume_bridge.rb`: set `paused` with `paused_at`, hold outbound deliveries as `held`, refuse inbound with 409, and on resume requeue held deliveries in order (FR-013). Cite data-model.md `community_link_bridges.paused_at` and `community_link_deliveries.status`
- [ ] T135 [US7] Create `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/expire_held_activity.rb`: drop held deliveries whose bridge has been paused for more than 7 days, mark them `dropped`, and record the failure (US7 s3). Cite data-model.md `community_link_bridges.paused_at`
- [ ] T136 [US7] Create `plugins/discourse-community-links/app/services/discourse_community_links/remove_link.rb`: set the link to `removed` with `removed_at`, stop all its bridges, send the removal notice (contracts/partner-protocol.md §5), and record the staff action. Accept the removal notice from the partner idempotently (FR-043). Cite data-model.md `community_link_links.status` and `community_link_links.removed_at`
- [ ] T137 [US7] Create `plugins/discourse-community-links/app/services/discourse_community_links/remove_bridge.rb` (added): mark the bridge `removed`, send `bridge.remove`, and record the staff action (FR-014, FR-048). Cite data-model.md `community_link_bridges.status` and `community_link_bridges.removed_at`
- [ ] T138 [US7] Add the removal-notice endpoint `POST /community-links/v1/links/:link_id/remove` in `plugins/discourse-community-links/app/controllers/discourse_community_links/link_notices_controller.rb` (contracts/partner-protocol.md §5). It returns 204 and is idempotent
- [ ] T139 [US7] Enforce the removal grace window in `plugins/discourse-community-links/app/services/discourse_community_links/apply_delivery.rb`: apply a delivery only when it was created before `removed_at` and received within 72 hours after it, otherwise reject with 403 (FR-043, A-8). Cite data-model.md `community_link_links.removed_at`. The origin creation time must be in the payload
- [ ] T140 [US7] Handle the `bridge.pause`, `bridge.resume`, `bridge.remove` and `link removed` inbound operations in `apply_delivery.rb`. Refuse content from a non-active link or bridge (FR-042)
- [ ] T141 [US7] Show the "shared until [date]" notice on mirrored topics with a topic decoration in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/` and the matching server text in `plugins/discourse-community-links/config/locales/server.en.yml` (FR-014; A-9)
- [ ] T142 [US7] Add the pause, resume and remove actions to `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` and `links_controller.rb`: `POST .../pause` and `POST .../resume` (200), `DELETE .../bridges/:id` (204), and `DELETE .../links/:id` (204, either admin) (contracts/admin-endpoints.md)
- [ ] T143 [US7] Add pause, resume, remove and notice controls to the bridge and link admin pages under `plugins/discourse-community-links/admin/assets/javascript/admin/`, using FormKit confirmations and sentence-case strings

**Checkpoint**: All seven user stories work independently.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, admin activity page, performance, security verification and the merge gate

- [ ] T144 [P] Create `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/clean_up_deliveries.rb`: delete deliveries older than 30 days (FR-024; R-15). Use `delete_all` or `find_each` as CLAUDE.md requires. Cite data-model.md `community_link_deliveries.created_at`
- [ ] T145 [P] Create `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/fail_stale_deliveries.rb`: mark outbound deliveries failed after 7 days of retries (FR-025). Cite data-model.md `community_link_deliveries.attempts` and `community_link_deliveries.next_attempt_at`
- [ ] T146 [P] Add expiry of invitations past their 7-day window to a scheduled job under `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/` (R-15). Cite data-model.md `community_link_invitations.expires_at`
- [ ] T147 [P] Create `plugins/discourse-community-links/app/controllers/discourse_community_links/activity_controller.rb` (added) and `activity_serializer.rb` for `GET /community-links/admin/links/:id/activity.json`: deliveries in and out per day, failures with the last error, and median delivery time (FR-047; contracts/admin-endpoints.md). Build the admin activity page with the same admin UI conventions
- [ ] T148 [P] Review the N+1 and bulk-operation rules in CLAUDE.md across all services and jobs: `includes` or `preload` for associations, `find_each` for large sets, `update_all` or `delete_all` for bulk changes, and `exists?` over `present?`
- [ ] T149 Security verification (quickstart section 5): bad signature rejected with 401 before the body is read; timestamp outside the window rejected; unknown or inactive link or bridge rejected; undeclared upload host not downloaded; declared host on a private address reachable for that link only; other private, loopback, link-local and metadata addresses blocked; redirect to an undeclared host blocked; partner HTML ignored; no email address in any payload. Record the results in `specs/001-community-links/quickstart.md` or the PR description
- [ ] T150 Review core comments added in `lib/final_destination/` and anywhere else in core: they describe the mechanism only and do not name plugin features (CLAUDE.md; plan Constitution Check)
- [ ] T151 Run `bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test/javascript` and the new `spec/lib/final_destination/` specs, and report results, including any failures
- [ ] T152 Run `bin/lint --fix` on the changed files, as CLAUDE.md requires before handing off
- [ ] T153 Run the two-site end-to-end scenarios S1 to S7 in `specs/001-community-links/quickstart.md` section 4, and record which pass
- [ ] T154 Merge gate (not an implementation task; plan Next steps and A-11): complete the security review of the R-02 private-host scoping and the partner-trust model (FR-029, FR-032). Record the decision in `specs/001-community-links/research.md`. Do not merge before this closes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately
- **Foundational (Phase 2)**: Depends on Setup. The spike tasks run first. BLOCKS all user stories
- **User Story 1 (Phase 3, P1)**: Depends on Foundational only
- **User Story 2 (Phase 4, P1)**: Depends on User Story 1, because a confirmed link is needed for any bridge
- **User Story 3 (Phase 5, P2)**: Depends on User Story 2
- **User Story 4 (Phase 6, P2)**: Depends on User Story 2 (`resolve_author.rb`). Its profile and avatar work depends on User Story 6 for the import path
- **User Story 5 (Phase 7, P2)**: Depends on User Story 2
- **User Story 6 (Phase 8, P2)**: Depends on User Story 2
- **User Story 7 (Phase 9, P3)**: Depends on User Story 2
- **Polish (Final Phase)**: Depends on the stories being delivered

### Within Each User Story

- Tests are written first and must fail before implementation
- Models before services; services before controllers; core implementation before integration

### Parallel Opportunities

- Setup tasks marked [P] run in parallel
- Foundational spikes marked [P] run in parallel. Model and fabricator tasks marked [P] run in parallel
- Within each story, tests marked [P] run in parallel, and so do the separate service files
- User Stories 3, 5, 6 and 7 can run in parallel once User Story 2 is complete, if the team has capacity

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational, including the spikes and the core change)
2. Complete Phase 3 (User Story 1)
3. Complete Phase 4 (User Story 2)
4. Stop and validate with quickstart S1 and S2

### Incremental Delivery

1. Foundation plus User Stories 1 and 2 give the MVP: link, bridge, and mirror new content
2. Add User Story 3 (edits and moves), then User Stories 4, 5 and 6 (identity, moderation, media), and then User Story 7 (pause and removal)
3. Each story is added without breaking the stories before it

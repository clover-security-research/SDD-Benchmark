---

description: "Task list for Community Links"
---

# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/partner-protocol.md, contracts/admin-api.md, quickstart.md

**Tests**: Included. plan.md lists RSpec (model, service, request, job, system) and QUnit as required (Constitution Check: "Tests required"). Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently, subject to the dependency notes below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story label (US1 to US8) for story-phase tasks only
- Every task names its exact file path

## Path Conventions

- All work is in one new bundled plugin: `plugins/discourse-community-links/` (see plan.md, Project Structure). Backend lives under `app/` and `lib/community_links/`, frontend under `assets/javascripts/discourse/`, tests under `spec/` and `test/`.
- Citation form: `data-model.md` `Entity.field` points at the canonical field definition in `specs/001-community-links/data-model.md`. Constraints (lengths, uniqueness, enums, nullability) are not repeated here.
- **Guardrail**: no task touches `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/` or the other JSON:API Kit paths in `CODEOWNERS` (research R1). If a task seems to need that, stop and ask the engineer to contact `@discourse/dev-xp`. Core changes are not planned either. If a missing core extension point is found, record it as a new task here and do not patch core silently.
- Read the relevant skill before writing each kind of file: `.skills/discourse-migration` (migrations), `discourse-service-authoring` (services), `discourse-writing-rspec-tests` (specs), `discourse-writing-js-tests` (QUnit), `discourse-admin-ui` (admin pages), `discourse-site-settings` (settings), `discourse-frontend-conventions` (gjs/js).

## Decisions made while generating tasks

- The plan's `UsedCode` model has no table in data-model.md. Single use of an invite code is enforced by clearing `data-model.md` `Link.invite_digest` on use, so no `UsedCode` model is created.
- The delivery machinery (receive, send with retry, ordered apply with gap and missing-parent retry, echo flag) and the baseline stand-in account resolver are in Phase 2, because US2 (backfill), US3 and US5 all depend on them. Event-specific payload building and applying is done in US3.
- US2's backfill task (T052) copies topics through the US3 creation events, so it is last in US2 and depends on US3's T057 to T060. Everything else in US2 is independently testable.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton

- [X] T001 Create the plugin skeleton `plugins/discourse-community-links/plugin.rb` (register the plugin, `enabled_site_setting :community_links_enabled`, load `lib/community_links/*`, require the models, jobs and controllers) and `plugins/discourse-community-links/about.json`
- [X] T002 [P] Define the plugin settings in `plugins/discourse-community-links/config/settings.yml`: `community_links_enabled` (default false), `community_links_max_links` (default 10), `community_links_max_upload_mb` (default 25, max 100), `community_links_backfill_topics` (default 30, 0 disables) per FR-030 and the `discourse-site-settings` skill
- [X] T003 [P] Create the translation files `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with setting descriptions and the shared keys (sentence case, placeholders instead of split strings, FR-034)
- [X] T004 [P] Define all routes in `plugins/discourse-community-links/config/routes.rb`: `/community-links/v1/*` per `contracts/partner-protocol.md`, and the admin and category-manager endpoints per `contracts/admin-api.md`. Add the admin sidebar entry and Ember route map entries for the admin pages created later.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, signing, authorization, fetching and the delivery pipeline that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema (migrations)

- [X] T005 Write the migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_links.rb` creating `community_links_links` and `community_links_approved_hosts` as defined by `data-model.md` Link (`Link.handle`, `Link.display_name`, `Link.partner_url`, `Link.partner_title`, `Link.partner_logo_url`, `Link.partner_description`, `Link.remote_link_uuid`, `Link.status`, `Link.secret_enc`, `Link.previous_secret_enc`, `Link.previous_secret_expires_at`, `Link.identity_matching`, `Link.invite_digest`, `Link.invite_expires_at`, `Link.removed_at`, `Link.removed_by_id`) and ApprovedHost (`ApprovedHost.link_id`, `ApprovedHost.host`, `ApprovedHost.approved_by_id`, `ApprovedHost.allow_plain_http`), including the unique indexes the data model requires
- [X] T006 Write the migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_bridges.rb` creating `community_links_bridges` and `community_links_bridge_approvals` per `data-model.md` Bridge (`Bridge.link_id`, `Bridge.category_id`, `Bridge.remote_category_uuid`, `Bridge.remote_category_name`, `Bridge.direction`, `Bridge.status`, `Bridge.local_accepted_at`, `Bridge.remote_accepted_at`, `Bridge.proposed_by_id`, `Bridge.paused_by_restriction`, `Bridge.restricted_approved_by_id`, `Bridge.moderators_group_id`, `Bridge.backfill_completed_at`) and "Supporting records". The unique category index covers non-removed bridges only.
- [X] T007 Write the migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_mirroring.rb` creating `community_links_mirrored_topics`, `community_links_mirrored_posts` and `community_links_remote_authors` per `data-model.md` MirroredTopic (`MirroredTopic.topic_id`, `MirroredTopic.bridge_id`, `MirroredTopic.origin`, `MirroredTopic.topic_uuid`, `MirroredTopic.last_applied_sequence`, `MirroredTopic.next_out_sequence`, `MirroredTopic.read_only_since`), MirroredPost (`MirroredPost.post_id`, `MirroredPost.mirrored_topic_id`, `MirroredPost.post_uuid`, `MirroredPost.remote_author_id`, `MirroredPost.origin`) and RemoteAuthor (`RemoteAuthor.link_id`, `RemoteAuthor.remote_user_uuid`, `RemoteAuthor.user_id`, `RemoteAuthor.kind`, `RemoteAuthor.remote_username`, `RemoteAuthor.remote_name`, `RemoteAuthor.remote_avatar_url`, `RemoteAuthor.remote_profile_url`, `RemoteAuthor.claims_moderator`)
- [X] T008 Write the migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_deliveries.rb` creating `community_links_deliveries` per `data-model.md` Delivery (`Delivery.delivery_uuid`, `Delivery.link_id`, `Delivery.bridge_id`, `Delivery.direction`, `Delivery.event`, `Delivery.topic_uuid`, `Delivery.sequence`, `Delivery.payload`, `Delivery.status`, `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.last_error`, `Delivery.queued_at`, `Delivery.completed_at`) with the three indexes listed there

### Models, libraries and authorization

- [X] T009 [P] Create the `CommunityLinks::Link` and `CommunityLinks::ApprovedHost` models in `plugins/discourse-community-links/app/models/community_links/link.rb` and `plugins/discourse-community-links/app/models/community_links/approved_host.rb`. Validate `data-model.md` `Link.handle`, `Link.partner_url`, `Link.status` and `ApprovedHost.host`, and enforce the Link rules (link limit from the `max_links` setting, status transitions with `removed` terminal). Encrypt `data-model.md` `Link.secret_enc` and `Link.previous_secret_enc` at rest.
- [X] T010 [P] Create the `CommunityLinks::Bridge` model in `plugins/discourse-community-links/app/models/community_links/bridge.rb`, covering `data-model.md` `Bridge.direction`, `Bridge.status`, `Bridge.category_id` and the rule that only a bridge with both `Bridge.local_accepted_at` and `Bridge.remote_accepted_at` set is active
- [X] T011 [P] Create `CommunityLinks::MirroredTopic`, `CommunityLinks::MirroredPost` and `CommunityLinks::RemoteAuthor` in `plugins/discourse-community-links/app/models/community_links/mirrored_topic.rb`, `.../mirrored_post.rb` and `.../remote_author.rb`, covering `data-model.md` `MirroredTopic.topic_id`, `MirroredTopic.topic_uuid`, `MirroredPost.post_uuid`, `RemoteAuthor.kind` and the `RemoteAuthor.link_id` plus `RemoteAuthor.remote_user_uuid` uniqueness
- [X] T012 [P] Create the `CommunityLinks::Delivery` model in `plugins/discourse-community-links/app/models/community_links/delivery.rb` with scopes for due, held and expired rows, covering `data-model.md` `Delivery.event`, `Delivery.status`, `Delivery.direction` and `Delivery.delivery_uuid`
- [X] T013 [P] Implement HMAC signing and verification in `plugins/discourse-community-links/lib/community_links/signature.rb` per `contracts/partner-protocol.md` Authentication and research R2/R3: HKDF secret derivation from the token and both nonces, `secure_compare`, a ±5 minute skew window, the current secret then the previous secret while `data-model.md` `Link.previous_secret_expires_at` is open, and the per-link match key derivation from research R7
- [X] T014 [P] Add the Guardian extension in `plugins/discourse-community-links/lib/community_links/guardian_extension.rb` and wire it in `plugin.rb`: `can_manage_community_links?` (admin), `can_manage_community_bridge?(category)` (admin or member of a category moderation group, and only if the plugin is enabled), and `can_edit_mirrored_topic?` hooks used later by US7
- [X] T015 [P] Implement the link-scoped SSRF fetcher in `plugins/discourse-community-links/lib/community_links/safe_fetcher.rb` per research R6 and FR-028: only the partner address and announced hosts, private addresses only for a `data-model.md` `ApprovedHost.host` row on the same link, loopback, link-local and metadata addresses always rejected first, validation on every redirect hop (max 3) and on the connected IP, and plain HTTP only when `data-model.md` `ApprovedHost.allow_plain_http` is set. Build it on `FinalDestination` and `FinalDestination::HTTP` and never disable TLS verification.
- [X] T016 [P] Implement the outbound client in `plugins/discourse-community-links/lib/community_links/partner_client.rb`: signs requests with T013, uses T015 for transport with timeouts, and returns a typed result that distinguishes success, retryable failure, and `410 bridge_gone`/`link_removed`
- [X] T017 [P] Register the custom `StaffActionLogger` actions in `plugin.rb` and add `plugins/discourse-community-links/lib/community_links/audit.rb`, a small helper used by services to log link invited, accepted, removed, secret rotated, bridge proposed, accepted, paused, removed, and approvals of private hosts, restricted categories and identity matching (FR-031). Add the action labels to `plugins/discourse-community-links/config/locales/server.en.yml`.
- [X] T018 [P] Create the fabricators `plugins/discourse-community-links/spec/fabricators/link_fabricator.rb`, `.../bridge_fabricator.rb`, `.../delivery_fabricator.rb` and `.../remote_author_fabricator.rb`, plus a two-site spec helper in `plugins/discourse-community-links/spec/support/two_sites.rb` that routes partner HTTP calls between two simulated sites with stubbed requests (plan.md, Testing)

### Delivery pipeline (event-agnostic)

- [X] T019 Create the module `plugins/discourse-community-links/lib/community_links.rb` with `CommunityLinks.applying_remote_change { }` (thread-local flag, research R5) and `CommunityLinks.enabled?`, and require it from `plugin.rb`
- [X] T020 Create the base controllers `plugins/discourse-community-links/app/controllers/community_links/base_controller.rb` (404 when the plugin is disabled, session auth, CSRF) and `plugins/discourse-community-links/app/controllers/community_links/protocol_controller.rb` (signed requests: verify with T013, then the ordered pre-checks from `contracts/partner-protocol.md`: feature enabled, link `active`, bridge `active` with a direction that allows the change, delivery id not seen in 30 days). Add the per-link inbound rate cap using `RateLimiter`, answering 429, sized for 20 deliveries per second (FR-020).
- [X] T021 Implement the capture and send path: `plugins/discourse-community-links/lib/community_links/event_capture.rb` (the registration point for event handlers, skipped while the T019 flag is set, assigns the per-topic `data-model.md` `MirroredTopic.next_out_sequence` and writes a `queued` Delivery row in the same transaction as the change), and the job `plugins/discourse-community-links/app/jobs/regular/community_links/send_delivery.rb` (re-checks feature, link and bridge state at send time, holds deliveries while the bridge is paused, retries with backoff from 1 minute to 6 hours for up to 7 days, treats every failure as retryable except `410 bridge_gone`, FR-019)
- [X] T022 Implement receiving and ordered applying: the `Delivery::Receive` service in `plugins/discourse-community-links/app/services/community_links/delivery/receive.rb` (authenticate, de-duplicate on `data-model.md` `Delivery.delivery_uuid`, enqueue, answer 202), the `Delivery::Apply` service in `plugins/discourse-community-links/app/services/community_links/delivery/apply.rb`, and the job `plugins/discourse-community-links/app/jobs/regular/community_links/apply_delivery.rb`. Apply takes a `DistributedMutex` per mirrored topic, applies by `Delivery.sequence` (a gap is re-enqueued, a lower sequence is a no-op), retries a missing parent up to 10 times 30 seconds apart then marks the delivery `failed`, re-checks link and bridge state at apply time, and dispatches to event handlers registered by later stories (FR-004, FR-018, research R4).
- [X] T023 Add `POST /deliveries` handling to `plugins/discourse-community-links/app/controllers/community_links/protocol_controller.rb` using `Delivery::Receive`: 202 for accepted and duplicate, 401, 403, 410, 413 and 429 as in `contracts/partner-protocol.md`
- [X] T024 Implement the baseline remote-author resolver `plugins/discourse-community-links/app/services/community_links/identity/resolve.rb` for the stand-in case only (FR-021): one stand-in per `data-model.md` `RemoteAuthor.link_id` and `RemoteAuthor.remote_user_uuid`, username from `RemoteAuthor.remote_username` plus the `Link.handle` in dot form, made unique with a numeric suffix and never taking over an existing account, no email (reserved `.invalid` placeholder), no password, login disabled, never active in any login path (research R7). Matching, opt-out, the profile card and avatars are added in US4.

### Foundational tests

- [X] T025 [P] Write `plugins/discourse-community-links/spec/lib/community_links/signature_spec.rb` (valid and invalid signature, skew window, previous secret valid for exactly 24 hours then rejected, derivation matches on both sides)
- [X] T026 [P] Write `plugins/discourse-community-links/spec/lib/community_links/safe_fetcher_spec.rb` (unapproved host refused, private host refused until approved on that link only, not valid on another link, loopback, link-local and metadata always refused even if approved, redirect to a forbidden host refused on a later hop, more than 3 redirects refused, plain HTTP only for approved hosts)
- [X] T027 [P] Write `plugins/discourse-community-links/spec/requests/community_links/protocol_auth_spec.rb` (pre-check order, disabled feature, inactive link, duplicate id returns 202 without re-applying, rate cap returns 429)
- [X] T028 [P] Write `plugins/discourse-community-links/spec/services/community_links/delivery/apply_spec.rb` and `plugins/discourse-community-links/spec/jobs/community_links/send_delivery_spec.rb` (out-of-order and duplicate deliveries applied once in order, gap retry, missing-parent retry limit, backoff schedule, `bridge_gone` ends retries, held while paused, cancelled state is never sent) using a stub event handler

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Admins link two communities (Priority: P1) 🎯 MVP

**Goal**: Two admins complete invite, accept and confirm, and both sites list an active link with no secret shown.

**Independent Test**: Two simulated sites complete invite → accept → confirm, both list the link as active, and no secret appears in any response or log. Expired, used and malformed codes, the link limit and rotation behave as specified.

### Tests for User Story 1

- [X] T029 [P] [US1] Write `plugins/discourse-community-links/spec/services/community_links/link_spec.rb` covering invite, accept, confirm and rotate (code valid 7 days and single use, expired, used and malformed codes refused with no link created, link limit refused, rotation accepts the new secret and the old one for exactly 24 hours)
- [X] T030 [P] [US1] Write `plugins/discourse-community-links/spec/requests/community_links/links_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/community_links/handshake_spec.rb` for the endpoints in `contracts/admin-api.md` (`/admin/links*`) and `contracts/partner-protocol.md` (`describe`, `handshake`), including status codes, admin-only access, 404 when disabled, and that no response body or log line contains the secret
- [X] T031 [P] [US1] Write the system spec `plugins/discourse-community-links/spec/system/community_links/link_admins_spec.rb` with a page object in `plugins/discourse-community-links/spec/system/page_objects/pages/community_links_admin.rb` for the invite and accept-with-confirmation flows

### Implementation for User Story 1

- [X] T032 [P] [US1] Implement `CommunityLinks::Link::Invite` in `plugins/discourse-community-links/app/services/community_links/link/invite.rb`: create the random token, store only `data-model.md` `Link.invite_digest` and `Link.invite_expires_at`, set `Link.status` to `invited`, return the code once, log through T017
- [X] T033 [P] [US1] Implement the public description builder `plugins/discourse-community-links/lib/community_links/site_description.rb` and the `GET /describe` action in `plugins/discourse-community-links/app/controllers/community_links/protocol_controller.rb` (title, URL, logo, upload hosts, protocol version, and only categories visible to everyone, FR-033; 404 when the feature is disabled)
- [X] T034 [US1] Implement `CommunityLinks::Link::Accept` in `plugins/discourse-community-links/app/services/community_links/link/accept.rb`: decode the code, fetch the partner's `describe` through T015/T016 for the confirmation preview (FR-005), then on confirmation call the partner's `POST /handshake`, derive the secret with T013 and activate. Reject incompatible protocol versions at link time. Depends on T032 and T033.
- [X] T035 [US1] Implement `CommunityLinks::Link::Confirm` in `plugins/discourse-community-links/app/services/community_links/link/confirm.rb` and the `POST /handshake` action in `plugins/discourse-community-links/app/controllers/community_links/protocol_controller.rb`: validate the token digest and expiry, burn it, derive the secret, set `data-model.md` `Link.remote_link_uuid` and `Link.status` to `active`, answering 410, 422 or 409 as in the contract. Depends on T032.
- [X] T036 [P] [US1] Implement `CommunityLinks::Link::RotateSecret` in `plugins/discourse-community-links/app/services/community_links/link/rotate_secret.rb` (new secret becomes current, old one moves to `Link.previous_secret_enc` with `Link.previous_secret_expires_at` exactly 24 hours ahead) and the scheduled job `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire_secret.rb` that clears expired previous secrets
- [X] T037 [P] [US1] Create the serializer `plugins/discourse-community-links/app/serializers/community_links/link_serializer.rb` (partner title, address, status, bridge count, last successful delivery per direction per FR-002; never any secret field)
- [X] T038 [US1] Implement `plugins/discourse-community-links/app/controllers/community_links/links_controller.rb` for `GET /admin/links`, `POST /admin/links`, `POST /admin/links/preview`, `POST /admin/links/accept` and `POST /admin/links/:id/rotate_secret` per `contracts/admin-api.md`, using the services above. Depends on T032, T034, T036 and T037.
- [X] T039 [P] [US1] Implement the scheduled job `plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_description.rb` (daily refresh of `data-model.md` `Link.partner_title`, `Link.partner_logo_url` and `Link.partner_description` through T015; newly announced hosts needing private access are not auto-approved)
- [X] T040 [US1] Build the admin links page in `plugins/discourse-community-links/assets/javascripts/discourse/routes/admin-plugins-show-community-links.js` with its template and component `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-list.gjs`: link list, invite flow showing the code once, accept flow with the partner details confirmation step, rotate action. Follow `discourse-admin-ui`, FormKit and ui-kit, with BEM styles in `plugins/discourse-community-links/assets/stylesheets/community-links.scss` and strings in `plugins/discourse-community-links/config/locales/client.en.yml`.
- [X] T041 [P] [US1] Write the QUnit component test `plugins/discourse-community-links/test/javascripts/components/community-links-list-test.gjs` (list columns, code shown once, confirmation step before accept, no secret rendered)

**Checkpoint**: US1 is fully functional and independently testable (MVP).

---

## Phase 4: User Story 2 - Category managers bridge a category (Priority: P1)

**Goal**: A category manager proposes a bridge, the partner's manager accepts, and recent topics are copied in the chosen direction.

**Independent Test**: Propose and accept a bridge between two test categories. Nothing is sent before both sides accept. Pause holds, remove stops, and a topic is on at most one bridge. The recent-topic copy is verified once T052 lands.

### Tests for User Story 2

- [X] T042 [P] [US2] Write `plugins/discourse-community-links/spec/services/community_links/bridge_spec.rb` (propose, accept by both sides, pause holds outgoing for up to 7 days and resume sends, remove keeps copies, inactive bridge sends and applies nothing, one bridge per category and per topic, restricted category refused for managers and allowed after admin approval, subcategory more restrictive than parent not mirrored, category made restricted afterwards pauses the bridge until re-approved)
- [X] T043 [P] [US2] Write `plugins/discourse-community-links/spec/requests/community_links/bridges_controller_spec.rb` for `POST /bridges`, `PUT /bridges/:id`, `DELETE /bridges/:id`, `GET /links/:id/categories` (503 `partner_categories_unavailable` blocks proposals) and `POST /admin/bridges/:id/approve_restricted` per `contracts/admin-api.md`, and for the partner bridge endpoints in `contracts/partner-protocol.md`, including who may call each

### Implementation for User Story 2

- [X] T044 [P] [US2] Implement `CommunityLinks::Bridge::Propose` in `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb`: check the manager guardian (T014), the category visibility rule (FR-007, research R10, category must not be read restricted unless `data-model.md` `Bridge.restricted_approved_by_id` is set), uniqueness on `Bridge.category_id`, store `Bridge.direction` from the local viewpoint, call the partner's `POST /bridges` through T016, and log through T017
- [X] T045 [P] [US2] Implement `CommunityLinks::Bridge::Accept` in `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` (sets the local or remote acceptance timestamp, the bridge becomes `active` only when both are set, and notifies the partner)
- [X] T046 [P] [US2] Implement `CommunityLinks::Bridge::Pause` and `CommunityLinks::Bridge::Resume` in `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb` and `.../resume.rb` (pausing marks queued outgoing deliveries `held`, resuming releases deliveries held less than 7 days and expires older ones, and a bridge paused by `data-model.md` `Bridge.paused_by_restriction` resumes only after admin re-approval)
- [X] T047 [P] [US2] Implement `CommunityLinks::Bridge::Remove` in `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb`: set `Bridge.status` to `removed`, cancel queued deliveries, notify the partner via `DELETE /bridges/:uuid`, leave existing copies in place. Also use it for the partner's `410 bridge_gone` answer (FR-019).
- [X] T048 [P] [US2] Implement `CommunityLinks::Bridge::ApproveRestricted` in `plugins/discourse-community-links/app/services/community_links/bridge/approve_restricted.rb`, writing a `community_links_bridge_approvals` record, setting `Bridge.restricted_approved_by_id` or approving a restricted subcategory, and logging through T017
- [X] T049 [US2] Add the partner bridge endpoints (`POST /bridges`, `POST /bridges/:uuid/accept`, `/pause`, `/resume`, `DELETE /bridges/:uuid`) to `plugins/discourse-community-links/app/controllers/community_links/protocol_controller.rb`, answering 404, 422 and 410 `bridge_gone` per `contracts/partner-protocol.md`. Depends on T044 to T047.
- [X] T050 [US2] Implement `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb` and `plugins/discourse-community-links/app/serializers/community_links/bridge_serializer.rb` for the manager endpoints in `contracts/admin-api.md`, including `GET /links/:id/categories`. Depends on T044 to T048.
- [X] T051 [P] [US2] Implement subcategory handling in `plugins/discourse-community-links/lib/community_links/subcategory_mirror.rb` (a bridge covers the category and its subcategories including later ones, FR-008; the partner creates the matching subcategory on first use; a subcategory more restricted than its bridged parent is not mirrored without admin approval, FR-007) and the `category_updated` hook in `plugin.rb` that sets `Bridge.paused_by_restriction` when a bridged category becomes restricted
- [X] T052 [US2] Implement the backfill job `plugins/discourse-community-links/app/jobs/regular/community_links/backfill.rb`, started on activation by `Bridge::Accept`: queue up to `community_links_backfill_topics` recent topics (closed topics included with their closed state, all posts, allowed direction(s) only, 0 disables), then set `data-model.md` `Bridge.backfill_completed_at`. **Depends on US3 T057 to T060.**
- [X] T053 [US2] Build the category settings "Community links" tab in `plugins/discourse-community-links/assets/javascripts/discourse/components/category-community-links.gjs`, connected through the category settings plugin outlet or API (research R11): choose link, partner category and direction, accept, pause, resume and remove, a prompt for admins to enable `enable_category_group_moderation` (FR-006), and the admin approval of restricted categories. Strings go in `plugins/discourse-community-links/config/locales/client.en.yml`.
- [X] T054 [P] [US2] Write the QUnit test `plugins/discourse-community-links/test/javascripts/components/category-community-links-test.gjs` (direction options default to two-way, blocked state when partner categories are unavailable, moderation-setting prompt)

**Checkpoint**: US2 works independently, except the recent-topic copy, which completes when T052 runs after US3.

---

## Phase 5: User Story 3 - One conversation across both sites (Priority: P1)

**Goal**: Topics, replies, edits, state changes, deletions, recoveries and moves appear on the partner within seconds, in order, exactly once, with no echo.

**Independent Test**: With a two-way bridge, create a topic on A, reply on B, edit the first post on A, close on B and move on A. Both sites show the same posts, order, edits and state.

### Tests for User Story 3

- [X] T055 [P] [US3] Write `plugins/discourse-community-links/spec/lib/community_links/payload_builder_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/payload_applier_spec.rb` (the body matches `contracts/partner-protocol.md` Delivery body, only `raw` is carried, a received `cooked` field is ignored, whispers, hidden posts, small actions and PMs are never built, the receiving site's own pipeline renders the post, and the FR-015 policy exceptions apply while bans or silences of matched users, watched and blocked words and maximum size are still enforced)
- [X] T056 [P] [US3] Write the two-site request spec `plugins/discourse-community-links/spec/requests/community_links/mirroring_spec.rb` covering scenarios 1 to 11 of the story: create, reply with normal notifications, edit of title, body, category within the tree and tags, closed, pinned, unlisted and archived, delete and recover, move within the tree, move out and back, receive-only and send-only directions, duplicates and out-of-order deliveries, no echo of received changes, replies to a deleted topic discarded and logged, a reply after a move joins the same topic, and nothing sent or applied while the feature is disabled

### Implementation for User Story 3

- [X] T057 [US3] Implement outgoing serialization in `plugins/discourse-community-links/lib/community_links/payload_builder.rb` for `topic_created`, `post_created`, `post_edited`, `topic_status`, `post_deleted`, `post_recovered` and `topic_moved` per `data-model.md` `Delivery.event` and the Delivery body in `contracts/partner-protocol.md`: source text only, origin-assigned `MirroredTopic.topic_uuid` and `MirroredPost.post_uuid` references, author block without any email address, and never whispers, hidden posts, small-action posts or personal messages (FR-013, FR-017)
- [X] T058 [US3] Implement inbound application in `plugins/discourse-community-links/lib/community_links/payload_applier.rb`, registered as the T022 event handlers. Create topics and posts with `PostCreator` and `TopicCreator`, edit with `PostRevisor`, change status with `TopicStatusUpdater`, delete and recover with `PostDestroyer`, and move with the topic move services. Resolve authors through T024 and run everything inside `CommunityLinks.applying_remote_change`. Reject payloads that contain cooked HTML (FR-017). Create `MirroredTopic` and `MirroredPost` rows with the correct `MirroredTopic.origin`.
- [X] T059 [US3] Implement the narrow policy bypass for applied posts in `plugins/discourse-community-links/lib/community_links/payload_applier.rb` per research R9 and FR-015: skip only trust-level limits, rate limits, slow mode, the approval queue, minimum length and new-user link limits, gated by the thread-local flag so it cannot be reached from user input, and still enforce the bridge direction and tree boundary, bans, suspensions and silences of matched users, watched and blocked words, maximum post size and safe content handling. Depends on T058.
- [X] T060 [US3] Register the capture hooks in `plugins/discourse-community-links/lib/community_links/event_capture.rb` (and `plugin.rb`) for `topic_created`, `post_created`, `post_edited`, topic status changes, `post_destroyed`, `post_recovered`, and topic category or tag changes: only for topics in an active bridge whose direction allows sending, with `MirroredTopic` created for new local topics, skipped while the applying flag is set (echo prevention, FR-018). Depends on T057.
- [X] T061 [US3] Implement the tree-boundary logic for moves in `plugins/discourse-community-links/lib/community_links/event_capture.rb` and `.../payload_applier.rb`: a topic moved out of the bridged tree stops mirroring (and replies are discarded and logged), moved back it resumes, and replies are matched by origin uuids so moves never split a topic (FR-012, FR-016). A topic already on one bridge is never mirrored on another (FR-010, `data-model.md` `MirroredTopic.topic_id`).
- [X] T062 [P] [US3] Add `plugins/discourse-community-links/app/serializers/community_links/mirrored_topic_serializer.rb` and register the plugin serializer additions in `plugin.rb` so the client knows a topic or post is mirrored, and which link, for use by US4's badge and US7's notice

**Checkpoint**: US1, US2 and US3 work together, and T052 (backfill) can now be completed.

---

## Phase 6: User Story 4 - People active in both communities keep one identity (Priority: P2)

**Goal**: Stand-in accounts are clearly identified, and opted-in matching attributes posts to matched local users safely.

**Independent Test**: Mirror posts from an unmatched author (stand-in) and from a matching verified author with matching enabled (local account); verify the exclusions.

### Tests for User Story 4

- [X] T063 [P] [US4] Write `plugins/discourse-community-links/spec/services/community_links/identity_resolve_spec.rb` (stand-in naming with the handle and uniqueness variants, never merged into an existing account, no email and no login, matching only when `data-model.md` `Link.identity_matching` is on, both addresses verified, the local user active and non-staff and not opted out, never matched for admins and moderators, partner claim unverified falls back to a stand-in, opt-out leads to a stand-in afterwards, the identifier differs per link and no raw email is in any payload)
- [X] T064 [P] [US4] Write `plugins/discourse-community-links/spec/requests/community_links/identity_requests_spec.rb` for `PUT /admin/links/:id` (`identity_matching`, admin only, logged) and `PUT /users/me/community_links_opt_out` (204)

### Implementation for User Story 4

- [X] T065 [US4] Extend `plugins/discourse-community-links/app/services/community_links/identity/resolve.rb` with matching (research R7, FR-022): compare the per-link match key identifier from T013 only under the conditions above, set `data-model.md` `RemoteAuthor.kind` to `matched` or `stand_in`, and update `RemoteAuthor.remote_name`, `RemoteAuthor.remote_avatar_url` and `RemoteAuthor.remote_profile_url` on every delivery. A deleted or anonymised remote author keeps its row and user.
- [X] T066 [P] [US4] Implement the matching key hashing in the outgoing author block of `plugins/discourse-community-links/lib/community_links/payload_builder.rb`: `email_match` from the verified primary email only, `email_verified` flag, no raw email
- [X] T067 [P] [US4] Add the user preference `community_links_match_opt_out` (default false) as a registered user custom field in `plugin.rb`, the action `PUT /users/me/community_links_opt_out` in `plugins/discourse-community-links/app/controllers/community_links/preferences_controller.rb`, and the preference UI in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-preferences-account/community-links-opt-out.gjs`
- [X] T068 [P] [US4] Fetch stand-in avatars through `plugins/discourse-community-links/lib/community_links/safe_fetcher.rb` in `plugins/discourse-community-links/app/jobs/regular/community_links/refresh_remote_avatar.rb` (FR-028 applies to avatar fetches), keeping the default avatar on failure
- [X] T069 [P] [US4] Add the "Member of <Partner>" profile card with a link to `RemoteAuthor.remote_profile_url`: expose it with a user serializer extension in `plugin.rb` and render it in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-post-names/community-links-member-of.gjs`
- [X] T070 [P] [US4] Add the "via <Partner>" badge (fixed, not customizable, FR-023): serialize the flag from T062 for posts from remote authors and matched users, and render it with a post decorator in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/post-meta-data-poster-name/community-links-via-badge.gjs` with styles in `plugins/discourse-community-links/assets/stylesheets/community-links.scss`
- [X] T071 [US4] Extend `plugins/discourse-community-links/app/controllers/community_links/links_controller.rb` with `PUT /admin/links/:id` for `Link.identity_matching`, logged through T017. Add the toggle to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-list.gjs`.
- [X] T072 [P] [US4] Write the QUnit test `plugins/discourse-community-links/test/javascripts/components/community-links-via-badge-test.gjs` and add a system spec `plugins/discourse-community-links/spec/system/community_links/identity_spec.rb` for the badge and profile card

**Checkpoint**: US4 works independently of US5 to US8.

---

## Phase 7: User Story 5 - Moderation travels both ways (Priority: P2)

**Goal**: Partner moderators can moderate mirrored content within the bridge, and flags are shared as review items without flagger identity.

**Independent Test**: Close a mirrored topic and delete a mirrored post from the partner side, then raise and resolve a flag. Both sites end up consistent and no flagger identity is sent.

### Tests for User Story 5

- [X] T073 [P] [US5] Write `plugins/discourse-community-links/spec/services/community_links/moderation_spec.rb` (the partner-moderators group is created with the bridge, staff-visible only, ownerless and attached with `CategoryModerationGroup`, a stand-in is added when the partner claims moderation and removed when it later says otherwise, a matched local user is never added or removed, a stand-in moderator cannot act outside topics mirrored on that bridge)
- [X] T074 [P] [US5] Write `plugins/discourse-community-links/spec/requests/community_links/flags_spec.rb` (flag on a mirrored post creates a review item on both sites, resolving on one side resolves the other, no flagger identity or email appears in the payload, moderation actions by partner moderators are applied locally)

### Implementation for User Story 5

- [X] T075 [US5] Implement the partner-moderators group in `plugins/discourse-community-links/app/services/community_links/bridge/ensure_moderators_group.rb`: an automatic, ownerless group with staff-visible-only membership, stored in `data-model.md` `Bridge.moderators_group_id`, attached to the bridged category through `CategoryModerationGroup` (FR-024, research R8). Call it from `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` when the bridge becomes active, and remove the attachment from `.../bridge/remove.rb`.
- [X] T076 [US5] Implement the `moderator_claim` event in `plugins/discourse-community-links/lib/community_links/payload_builder.rb` and `.../payload_applier.rb`: update `data-model.md` `RemoteAuthor.claims_moderator` and add or remove group membership for stand-in accounts only, never for `RemoteAuthor.kind` `matched` (FR-025). Include `is_moderator` in the author block.
- [X] T077 [US5] Ensure moderation actions (close, pin, unlist, delete, recover, move within tree) by stand-in moderators are applied with the stand-in as actor through `PostDestroyer`, `PostRevisor` and `TopicStatusUpdater` in `plugins/discourse-community-links/lib/community_links/payload_applier.rb`. Confirm the grant never extends beyond category group moderation inside the bridged category (FR-025, FR-026), and that the actions are mirrored back through T060 hooks when they originate locally.
- [X] T078 [US5] Implement `flag_created` and `flag_resolved` events in `plugins/discourse-community-links/lib/community_links/payload_builder.rb`, `.../payload_applier.rb` and `.../event_capture.rb`: create a `ReviewableFlaggedPost` on the receiving site without flagger identity, and send `flag_resolved` when a review item for a mirrored post is resolved, with no re-echo (FR-026)

**Checkpoint**: US5 works independently of US4, US6, US7 and US8.

---

## Phase 8: User Story 6 - Attachments come along (Priority: P2)

**Goal**: Uploads in mirrored posts are re-hosted locally through the SSRF-hardened fetcher.

**Independent Test**: Mirror a post with an image from a partner on a private network, approve that host, take the partner offline, and confirm the local copy renders.

### Tests for User Story 6

- [X] T079 [P] [US6] Write `plugins/discourse-community-links/spec/lib/community_links/upload_rehoster_spec.rb` (rehost within the size limit and rewrite the body, oversized file keeps the original reference and records the error on the delivery, an upload on an unapproved or unannounced host is not downloaded, a private host works only after admin approval on that link, a failed download still mirrors the post)
- [X] T080 [P] [US6] Write `plugins/discourse-community-links/spec/requests/community_links/approved_hosts_spec.rb` for `PUT /admin/links/:id/approved_hosts` (admin only, 200, logged, scoped to the link)

### Implementation for User Story 6

- [X] T081 [US6] Implement `plugins/discourse-community-links/lib/community_links/upload_rehoster.rb`: find upload references in the received `raw`, download through T015 within `community_links_max_upload_mb` (maximum 100), store with `UploadCreator`, and rewrite the body to the local short URL. On any failure keep the original reference and write `data-model.md` `Delivery.last_error` (FR-027).
- [X] T082 [US6] Call the rehoster from the post create and edit paths in `plugins/discourse-community-links/lib/community_links/payload_applier.rb`, within the delivery application and without blocking other topics. Depends on T081.
- [X] T083 [US6] Implement approval of private hosts: `PUT /admin/links/:id/approved_hosts` in `plugins/discourse-community-links/app/controllers/community_links/links_controller.rb`, creating `data-model.md` `ApprovedHost.host` rows with `ApprovedHost.allow_plain_http`, logged through T017. A host the partner announces is never approved automatically.
- [X] T084 [P] [US6] Add the approved-hosts section (announced hosts needing approval, approve action, plain HTTP toggle) to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-list.gjs` with strings in `plugins/discourse-community-links/config/locales/client.en.yml`

**Checkpoint**: US6 works independently.

---

## Phase 9: User Story 7 - Unlinking and pausing are immediate (Priority: P2)

**Goal**: Removing a link stops everything at once in both directions, and mirrored topics stay as read-only history.

**Independent Test**: Remove a link with queued deliveries. None is sent or applied afterwards, both sides show the notice, and remote authors can no longer post in mirrored topics.

### Tests for User Story 7

- [X] T085 [P] [US7] Write `plugins/discourse-community-links/spec/services/community_links/link_remove_spec.rb` (all bridges removed, queued outgoing deliveries cancelled, signed removal notice sent, deliveries arriving later are rejected with 410 `link_removed` regardless of when they were queued, the partner side removes its link on the notice, mirrored topics keep content and get `data-model.md` `MirroredTopic.read_only_since`)
- [X] T086 [P] [US7] Write `plugins/discourse-community-links/spec/requests/community_links/unlink_spec.rb` for `DELETE /admin/links/:id` (204), `POST /links/removed` (signed, 204), the feature disabled mid-link (nothing sent, accepted or served until re-enabled), and the readonly guard for remote authors

### Implementation for User Story 7

- [X] T087 [US7] Implement `CommunityLinks::Link::Remove` in `plugins/discourse-community-links/app/services/community_links/link/remove.rb`: in one transaction set `data-model.md` `Link.status` to `removed` with `Link.removed_at` and `Link.removed_by_id`, remove all bridges via `Bridge::Remove` (T047), cancel queued outgoing deliveries, set `MirroredTopic.read_only_since`, then send the signed removal notice and log through T017 (FR-029)
- [X] T088 [US7] Add the `POST /links/removed` action to `plugins/discourse-community-links/app/controllers/community_links/protocol_controller.rb` and make the pre-checks answer 410 `link_removed` for every delivery after removal. Add the `DELETE /admin/links/:id` action to `plugins/discourse-community-links/app/controllers/community_links/links_controller.rb`. Re-check link state in the send and apply jobs (`plugins/discourse-community-links/app/jobs/regular/community_links/send_delivery.rb`, `.../apply_delivery.rb`) so a delivery queued before removal can never cross (SC-003).
- [X] T089 [P] [US7] Make mirrored topics read-only for remote authors after removal through the Guardian extension in `plugins/discourse-community-links/lib/community_links/guardian_extension.rb` (stand-in accounts cannot post or edit in topics with `MirroredTopic.read_only_since` set), covering the case where an author is a stand-in whose account still exists
- [X] T090 [P] [US7] Show the "This conversation was shared with <Partner> until <date>" notice: extend the serializer from T062 with the partner name and `read_only_since` date, and render it in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-posts/community-links-shared-until.gjs`, with strings in `plugins/discourse-community-links/config/locales/client.en.yml`
- [X] T091 [US7] Add the remove action with a confirmation dialog to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-list.gjs`, and add a QUnit test `plugins/discourse-community-links/test/javascripts/components/community-links-shared-until-test.gjs` for the notice

**Checkpoint**: US7 works independently, and no delivery crosses after unlink.

---

## Phase 10: User Story 8 - Admins can see and audit activity (Priority: P3)

**Goal**: Admins see delivery volumes, failures and latency, and every administrative action is audited.

**Independent Test**: Perform each admin action and confirm a staff action log entry. Generate failures and confirm they appear on the activity page.

### Tests for User Story 8

- [X] T092 [P] [US8] Write `plugins/discourse-community-links/spec/requests/community_links/activity_spec.rb` for `GET /admin/activity` (per-link per-day counts in each direction, failures with latest error, median latency from `data-model.md` `Delivery.queued_at` and `Delivery.completed_at`, admin only) and `plugins/discourse-community-links/spec/jobs/community_links/purge_deliveries_spec.rb` (rows older than 30 days removed, newer kept)
- [X] T093 [P] [US8] Write `plugins/discourse-community-links/spec/services/community_links/audit_spec.rb` asserting that link invited, accepted, removed and secret rotated, bridge proposed, accepted, paused and removed, and approvals of private hosts, restricted categories and identity matching each write a staff action log entry with the actor (FR-031)

### Implementation for User Story 8

- [X] T094 [US8] Implement `plugins/discourse-community-links/app/controllers/community_links/activity_controller.rb` and a query object `plugins/discourse-community-links/lib/community_links/activity_report.rb` aggregating per day in SQL, with the median via `percentile_cont` (research R12, FR-032)
- [X] T095 [P] [US8] Implement the scheduled job `plugins/discourse-community-links/app/jobs/scheduled/community_links/purge_deliveries.rb` deleting Delivery rows older than 30 days in batches
- [X] T096 [US8] Audit every service for missing log calls: confirm each of the actions listed in T017 calls `CommunityLinks::Audit` from its service in `plugins/discourse-community-links/app/services/community_links/`, add any that are missing, and make sure the staff action log filter shows the custom action names (locale keys in `plugins/discourse-community-links/config/locales/server.en.yml`)
- [X] T097 [US8] Build the activity page `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-activity.gjs` with its admin route, showing deliveries per day, failures with the latest error, and median latency per link, following `discourse-admin-ui` (d-table, empty state)
- [X] T098 [P] [US8] Write the QUnit test `plugins/discourse-community-links/test/javascripts/components/community-links-activity-test.gjs` (renders counts, failures and an empty state)

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening and verification across stories

- [X] T099 [P] Write a multi-site style integration spec `plugins/discourse-community-links/spec/integration/community_links/end_to_end_spec.rb` running the quickstart scenarios 1 to 8 across two sites with stubbed HTTP, including SC-001 (latency target in the happy path), SC-004 (post order, content and state match) and SC-006 (no private content, email or flagger identity leaves the site, and a partner gains no login or moderation power beyond its bridge)
- [X] T100 [P] Add `plugins/discourse-community-links/spec/requests/community_links/disabled_spec.rb` checking that every endpoint returns 404 with the feature disabled and that the jobs do nothing, plus an outbound-redaction check that the logs written by `plugins/discourse-community-links/lib/community_links/partner_client.rb` and the controllers never include secrets or signatures
- [X] T101 Review security-sensitive paths against the `CLAUDE.md` Security rules and the `security-review` skill: `plugins/discourse-community-links/lib/community_links/safe_fetcher.rb` (every redirect hop validated with `FinalDestination#validate_uri`, no TLS verification disabled, timeouts passed to `Net::HTTP.start`), `signature.rb` (constant-time comparison only), the protocol controller (no mass assignment, body size limit) and serializers (no secrets)
- [X] T102 [P] Verify translations: every user-facing string in `plugins/discourse-community-links/assets/javascripts/` and `plugins/discourse-community-links/app/` is in `config/locales/*.en.yml`, uses placeholders rather than split strings and is in sentence case (FR-034)
- [X] T103 [P] Check the rate cap and apply performance for 20 deliveries per second (FR-020) with a benchmark-style spec `plugins/discourse-community-links/spec/lib/community_links/inbound_rate_spec.rb`, and review the delivery indexes from T008 with `explain` on the due-delivery and ordering queries
- [ ] T104 Run `bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test` and walk through `specs/001-community-links/quickstart.md`, then fix any failure (NOT RUN: this environment has no Ruby, bundler, PostgreSQL or node_modules, so no spec, QUnit or boot check could be executed)
- [ ] T105 Run `bin/lint --fix` on all new files under `plugins/discourse-community-links/`, once, after implementation is complete (NOT RUN: `bin/lint` needs the Ruby and pnpm toolchains, which are not installed here)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup, and blocks all user stories
- **User Stories (Phases 3 to 10)**: depend on Foundational. Run in priority order (P1 → P2 → P3) or in parallel after the foundation.
- **Polish (Phase 11)**: depends on the stories you want to ship

### User Story Dependencies

- **US1 (P1)**: after Foundational. No story dependencies.
- **US2 (P1)**: after Foundational. Needs an active link for its manual flow (fabricated in specs), so it integrates with US1 but is testable with fabricated links. T052 (backfill) depends on US3 T057 to T060.
- **US3 (P1)**: after Foundational. Uses bridges fabricated in specs, and integrates with US2 in practice.
- **US4 (P2)**: after Foundational and US3 (needs the payload builder and applier from T057 and T058, and the serializer from T062).
- **US5 (P2)**: after US2 and US3 (T075 changes the Bridge::Accept and Bridge::Remove services, and T077 to T078 extend the applier).
- **US6 (P2)**: after US3 (T081 and T082 hook into the post applier) and US1 (T083 extends the links controller).
- **US7 (P2)**: after US1 and US2 (T087 reuses `Bridge::Remove`), and US3 for the read-only guard.
- **US8 (P3)**: after Foundational. T096 audits the services from every earlier story, so run it after them.

### Within Each Story

- Tests first, and confirm they fail
- Models and libraries before services, services before controllers, controllers before the UI
- Tasks that edit the same file are not marked [P] and run in task order. Files shared across stories: `protocol_controller.rb` (T020, T023, T033, T035, T049, T088), `links_controller.rb` (T038, T071, T083, T088), `payload_applier.rb` and `payload_builder.rb` (T057 to T061, T066, T076 to T078, T082), `community-links-list.gjs` (T040, T071, T084, T091).

### Parallel Opportunities

- Setup: T002, T003 and T004 together
- Foundational: T009 to T018 together after T005 to T008, and T025 to T028 together
- US1: T029 to T031 together, then T032, T033, T036, T037 and T039 together
- US2: T042 and T043, then T044 to T048 and T051 together
- US3: T055 and T056 together
- US4: T066 to T070 together; US5 and US6 can run in parallel with US4 by different people once US3 is done
- US7: T085 and T086, then T089 and T090 together

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Write plugins/discourse-community-links/spec/services/community_links/link_spec.rb"
Task: "Write plugins/discourse-community-links/spec/requests/community_links/links_controller_spec.rb and handshake_spec.rb"
Task: "Write plugins/discourse-community-links/spec/system/community_links/link_admins_spec.rb"

# Independent implementation pieces together:
Task: "Implement CommunityLinks::Link::Invite in .../services/community_links/link/invite.rb"
Task: "Implement site_description.rb and GET /describe"
Task: "Implement CommunityLinks::Link::RotateSecret and expire_secret.rb"
Task: "Create link_serializer.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **Stop and validate**: two sites complete the link flow and the secret is never shown
5. Note that US1 alone only gives a link. The first useful release is US1 + US2 + US3, because content only flows once bridges and mirroring exist.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate (link)
3. US2 → validate the bridge lifecycle
4. US3 → validate mirroring, then complete T052 (backfill) and re-validate US2 → first useful release
5. US4, US5, US6 and US7 in any order, each validated alone (ship US7 before general availability, because unlinking is a trust requirement)
6. US8 → audit and activity
7. Polish

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. Then: Developer A takes US1 then US7, Developer B takes US2 then US5, Developer C takes US3 then US4 and US6, and Developer D takes US8
3. Stories integrate through the shared files listed above, so merge those files in task order

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Each story is independently testable using fabricated links and bridges (T018), except for T052 as noted
- Commit after each task or logical group
- Stop at any checkpoint to validate a story on its own

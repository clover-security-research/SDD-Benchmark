---

description: "Task list for Community Links — bridge categories between Discourse communities"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (protocol-v1.md, admin-api.md, ui-contract.md), quickstart.md

**Tests**: Included. quickstart.md §1 lists the scenario → spec mapping that "the suite must contain", SC-006 requires security tests, and the repository rules (CLAUDE.md › Testing) require RSpec/QUnit per the project skills. Within each story, tests are written first and must fail before implementation. (Decision recorded here because nobody was available to confirm: tests are treated as requested.)

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8 from spec.md)
- Every task names its exact file path(s)

## Path Conventions

- Plugin root: `plugins/discourse-community-links/` (abbreviated nowhere — full paths are used in each task)
- Only core change: `lib/final_destination/ssrf_detector.rb` + `spec/lib/final_destination/ssrf_detector_spec.rb`
- Ruby models live in `app/models/community_links/`, services in `app/services/community_links/<area>/`, jobs in `app/jobs/{regular,scheduled}/community_links/`
- Frontend: user-facing code in `assets/javascripts/discourse/`, admin code in `admin/assets/javascripts/discourse/`, tests in `test/javascripts/`

## Data-model citations

Constrained fields are cited as `data-model.md` › `Entity.field`. Entity names map to data-model.md sections as follows: `Link` (§1), `Invitation` (§2 "Link invitation"), `Bridge` (§3), `CategoryMapping` (§4), `MirroredTopic` (§5), `MirroredPost` (§6), `RemoteAuthor` (§7), `PartnerModerator` (§8), `EmailFingerprint` (§9), `Delivery` (§10), `MirroredReviewable` (§11). The column table, validations, indexes and state transitions in each section are canonical; tasks only cite them.

## Decisions taken while generating tasks (no stakeholder available)

- **Link and Delivery are foundational.** Every story signs, verifies or records deliveries on a link, so `Link` and `Delivery` (and the signer, verifier, inbox and outbox they need) go in Phase 2. `Invitation` and the handshake belong to US1.
- **Shadow accounts are built in US2.** US2 needs mirrored posts attributed to their authors (US2 scenario 2), so the `RemoteAuthor` table and shadow-account resolver (FR-027) are built there. US4 adds avatar/name refresh, the profile card, fingerprints and confirmed matching. The tests for shadow creation and reuse are in US4 because that is where the spec's acceptance scenarios for them are.
- **Link removal is in US7.** US1's narrative mentions removing a link, but removal is defined by FR-037/FR-038 and tested in US7. US1 delivers invite, accept, list, detail and rotation.
- **Frontend field types.** Serializer additions to core models (`post`, `topic`, `user`, `category`) are typed by augmenting the core `Fields` interfaces from the plugin's own `model-types.ts`, the way `plugins/discourse-topic-voting` does it. Core interfaces are not edited ("Keep plugin fields out of core" in `.skills/discourse-writing-typescript`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the bundled plugin skeleton so it loads with the master switch off.

- [X] T001 Create plugin skeleton `plugins/discourse-community-links/plugin.rb` (name, about, version, `enabled_site_setting :community_links_enabled`, `register_asset "stylesheets/community-links.scss"`, `after_initialize` block that requires the engine and lib files), modelled on `plugins/boards/plugin.rb`
- [X] T002 [P] Create `plugins/discourse-community-links/lib/community_links/engine.rb` (isolated engine `CommunityLinks::Engine`, `engine_name "community_links"`) and mount it at `/community-links` from `plugins/discourse-community-links/plugin.rb` (research R1)
- [X] T003 [P] Create `plugins/discourse-community-links/package.json` and `plugins/discourse-community-links/tsconfig.json`, copying the structure of `plugins/boards/package.json` and `plugins/boards/tsconfig.json` with paths for `discourse/plugins/discourse-community-links/*`
- [X] T004 [P] Create `plugins/discourse-community-links/config/settings.yml` with `community_links_enabled` (bool, false, client), `community_links_max_links` (10, min 1, max 50), `community_links_backfill_topics` (30, min 0, max 200), `community_links_max_upload_size_mb` (25, min 1, max 100), `community_links_allow_private_hosts` (bool, true, hidden, `shadowed_by_global`), all but the master switch with `depends_on: [community_links_enabled]` and `area: community_links` (research R11; follow `.skills/discourse-site-settings`)
- [X] T005 [P] Create `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with site-setting descriptions, the admin plugin name and an empty `community_links` namespace for later strings (sentence case, FR-042)
- [X] T006 [P] Create empty BEM stylesheet `plugins/discourse-community-links/assets/stylesheets/community-links.scss` (block prefix `.community-links-`)
- [X] T007 [P] Create `plugins/discourse-community-links/README.md` describing the feature, protocol v1 and settings, linking to `specs/001-community-links/` (plan gate G14)
- [X] T008 Create `plugins/discourse-community-links/config/routes.rb` with empty route scopes for protocol (`/v1/...`), admin (`/admin/plugins/discourse-community-links/...`), category bridges and identity matches, plus `get "/.well-known/discourse-community-links"` wired in `plugins/discourse-community-links/plugin.rb` via `Discourse::Application.routes.append`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Security primitives, the `Link` and `Delivery` entities, request signing, SSRF-safe fetching, the inbox/outbox pipeline and the two-site test harness. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for foundational infrastructure ⚠️

- [X] T009 [P] Extend `spec/lib/final_destination/ssrf_detector_spec.rb` with specs for the block-scoped strict host policy: approved private host on 10/8, 172.16/12, 192.168/16, 100.64/10, fc00::/7 allowed; loopback, link-local, 0.0.0.0/8, `::`, 169.254.169.254 and `blocked_ip_blocks` refused even when approved; site-wide `allowed_internal_hosts` and own base URL do not bypass in strict mode; policy does not leak outside the block or across threads (research R4, FR-035)
- [X] T010 [P] Write `plugins/discourse-community-links/spec/lib/community_links/protocol/signer_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/protocol/verifier_spec.rb`: canonical string, `v1=` header, constant-time compare, ±300 s timestamp window, previous secret accepted at +23 h and rejected at +25 h after rotation (`freeze_time`), removed link → `link_gone` regardless of timestamp (contracts/protocol-v1.md §4, FR-006, FR-026, FR-037)
- [X] T011 [P] Write `plugins/discourse-community-links/spec/lib/community_links/safe_fetcher_spec.rb`: HTTPS required unless host is approved private host; host must be in per-link allow-list; ≤ 3 redirects, each hop re-checked (disallowed host or private IP on hop → abandoned); size cap and timeouts honoured (FR-034, FR-035)
- [X] T012 [P] Write `plugins/discourse-community-links/spec/lib/community_links/secret_box_spec.rb` (round trip, tamper detection, values never present in `inspect`/`as_json`) and `plugins/discourse-community-links/spec/models/community_links/link_spec.rb` (handle format/uniqueness among non-removed links, HTTPS rule for `partner_base_url`, secrets never serialized)
- [X] T013 [P] Write `plugins/discourse-community-links/spec/requests/community_links/inbox_controller_spec.rb`: verification order and status codes (410/401/413/429), `queued_at` > 7 days → 422 `expired`, duplicate delivery id → 202 and a single row, feature disabled → 503, unknown bridge removed → 410 `bridge_gone` (contracts/protocol-v1.md §4–5)
- [X] T014 [P] Write `plugins/discourse-community-links/spec/jobs/community_links/deliver_outgoing_spec.rb`: per-ordering-key sequence order (n+1 never before n is acknowledged), back-off `min(6 h, 1 min × 2^(attempt−1))` ±10 %, give up after 7 days → `failed`, 410 handling, 401 `stale` single re-sign retry, other 4xx → `failed` with `last_error` (contracts/protocol-v1.md §8)

### Implementation for foundational infrastructure

- [X] T015 Add the block-scoped strict host policy `FinalDestination::SSRFDetector.with_host_policy(allowed_private_hosts:, strict:)` stored in `ActiveSupport::IsolatedExecutionState` to `lib/final_destination/ssrf_detector.rb`; document it by mechanism only, without naming the plugin (research R4, plan Complexity Tracking, CLAUDE.md › Comments)
- [X] T016 [P] Implement `plugins/discourse-community-links/lib/community_links/secret_box.rb` (`ActiveSupport::MessageEncryptor` keyed from `Rails.application.key_generator.generate_key("community-links-secrets", 32)`) and add `token`, `secret`, `fingerprint_key`, `new_secret` to `Rails.application.config.filter_parameters` in `plugins/discourse-community-links/plugin.rb` (research R10)
- [X] T017 [P] Implement `plugins/discourse-community-links/lib/community_links/site_identity.rb`: stable `site_id` UUID generated once and stored in `PluginStore` on first enable, plus `discovery_document` (protocol versions, title, base URL, logo URL, upload hosts, endpoint paths) per contracts/protocol-v1.md §1
- [X] T018 Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_links.rb` with `bin/rails g plugin_migration create_community_links_links --plugin-name=discourse-community-links` (follow `.skills/discourse-migration`) for every column, null rule, default, length and unique/partial index of data-model.md › `Link.uuid`, `Link.role`, `Link.status`, `Link.handle`, `Link.partner_display_name`, `Link.partner_site_id`, `Link.partner_title`, `Link.partner_base_url`, `Link.partner_logo_url`, `Link.partner_upload_hosts`, `Link.approved_private_hosts`, `Link.protocol_version`, `Link.encrypted_secret`, `Link.encrypted_previous_secret`, `Link.secret_rotated_at`, `Link.encrypted_fingerprint_key`, `Link.allow_category_moderators`, `Link.partner_description_refreshed_at`, `Link.last_outgoing_success_at`, `Link.last_incoming_success_at`, `Link.activated_at`, `Link.removed_at`, `Link.removed_by`, `Link.created_by_id`
- [X] T019 Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_deliveries.rb` covering data-model.md › `Delivery.link_id`, `Delivery.bridge_id`, `Delivery.uuid`, `Delivery.direction`, `Delivery.event_type`, `Delivery.ordering_key`, `Delivery.sequence`, `Delivery.payload`, `Delivery.status`, `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.last_error`, `Delivery.warnings`, `Delivery.queued_at`, `Delivery.received_at`, `Delivery.completed_at`, including the unique `(link_id, direction, uuid)` index and the three listed indexes
- [X] T020 Implement model `plugins/discourse-community-links/app/models/community_links/link.rb`: enums for data-model.md › `Link.role`, `Link.status`, `Link.removed_by`; validations for `Link.handle` and `Link.partner_base_url` as specified there; accessors `secret`, `previous_secret`, `fingerprint_key` backed by `SecretBox` over `Link.encrypted_secret`, `Link.encrypted_previous_secret`, `Link.encrypted_fingerprint_key`; `accepts_previous_secret?` using `Link.secret_rotated_at`; `fetch_allow_list(kind)` built from `Link.partner_base_url`, `Link.partner_upload_hosts`, `Link.approved_private_hosts`; associations as listed in §1
- [X] T021 Implement model `plugins/discourse-community-links/app/models/community_links/delivery.rb`: enums for data-model.md › `Delivery.direction`, `Delivery.status`; `Delivery.last_error` truncation as specified; scopes `due`, `for_ordering_key`; helpers to append to `Delivery.warnings`; `complete!` clears `Delivery.payload` and sets `Delivery.completed_at`
- [X] T022 [P] Implement `plugins/discourse-community-links/lib/community_links/protocol/signer.rb` and `plugins/discourse-community-links/lib/community_links/protocol/verifier.rb` per contracts/protocol-v1.md §4 (canonical string, headers, `ActiveSupport::SecurityUtils.secure_compare`, previous-secret window from T020)
- [X] T023 [P] Implement `plugins/discourse-community-links/lib/community_links/safe_fetcher.rb`: wraps every link fetch in `FinalDestination::SSRFDetector.with_host_policy(strict: true, allowed_private_hosts: link approvals)`, uses `FinalDestination` with `max_redirects: 0` and `FinalDestination::HTTP`, follows ≤ 3 redirects manually re-running scheme, allow-list and `FinalDestination.new(url).validate_uri` checks per hop, enforces connect 5 s / total 15 s (uploads 30 s) and a byte cap; supports signed GET/POST via the signer (research R4, CLAUDE.md › Security)
- [X] T024 [P] Implement `plugins/discourse-community-links/lib/community_links/echo_guard.rb` (`IsolatedExecutionState` flag with `applying { }` and `active?`) (research R8)
- [X] T025 [P] Implement `plugins/discourse-community-links/lib/community_links/guardian_extensions.rb` with `can_manage_community_links?`, `can_manage_category_bridges?(category, link = nil)`, `can_view_community_link_activity?` per contracts/admin-api.md, and register it via `reloadable_patch { Guardian.prepend(...) }` in `plugins/discourse-community-links/plugin.rb`
- [X] T026 Implement `plugins/discourse-community-links/lib/community_links/protocol/event_types.rb` (v1 catalogue from contracts/protocol-v1.md §5.2, content vs control classification) and `plugins/discourse-community-links/lib/community_links/appliers/registry.rb` mapping event names to applier classes, with unknown events → `rejected` `unknown_event`
- [X] T027 Implement `plugins/discourse-community-links/app/controllers/community_links/protocol_base_controller.rb` (skip CSRF/XHR/`login_required`, `requires_plugin`, 503 when disabled, verifier from T022, body ≤ 2 MB, per-link 60/s rate limit) and `plugins/discourse-community-links/app/controllers/community_links/inbox_controller.rb` (`queued_at` ≤ 7 days, `INSERT … ON CONFLICT DO NOTHING` into deliveries with `Delivery.received_at` set from local time, enqueue apply job, `202`) per contracts/protocol-v1.md §4–5
- [X] T028 Implement `plugins/discourse-community-links/lib/community_links/outbox.rb` (enqueue outgoing `Delivery` rows with `Delivery.ordering_key`/`Delivery.sequence`, `held` when the bridge is paused, enqueue the deliver job after commit) and `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb` (critical queue, per-link `DistributedMutex`, signed POST through `SafeFetcher`, retry policy and 410 handling per contracts/protocol-v1.md §8, updates `Link.last_outgoing_success_at`)
- [X] T029 Implement `plugins/discourse-community-links/app/jobs/regular/community_links/apply_incoming.rb`: re-checks link/bridge state and direction, sequence-gap and missing-parent retry (≤ 10 × 30 s, then `failed`) using `MirroredTopic.last_applied_sequence` when present, dispatches through the applier registry inside `EchoGuard.applying`, records `rejected`/`failed`/`completed` and updates `Link.last_incoming_success_at` (research R8, FR-025, FR-026)
- [X] T030 [P] Implement scheduled jobs `plugins/discourse-community-links/app/jobs/scheduled/community_links/retry_sweeper.rb` (every minute, re-enqueue due deliveries) and `plugins/discourse-community-links/app/jobs/scheduled/community_links/prune_deliveries.rb` (daily, delete rows older than 30 days per data-model.md › `Delivery` retention)
- [X] T031 [P] Create Fabricators `plugins/discourse-community-links/spec/fabricators/link_fabricator.rb` and `plugins/discourse-community-links/spec/fabricators/delivery_fabricator.rb`
- [X] T032 Implement the in-process two-site harness `plugins/discourse-community-links/spec/support/partner_site_helper.rb`: WebMock stubs for the partner's discovery, handshake, inbox, offered-categories and control endpoints that sign/verify with the shared secret and route payloads into assertions or back into the local inbox (plan › Testing, quickstart.md §1)

**Checkpoint**: Plugin boots with the switch off; signed requests round-trip; the inbox accepts and dedups; the outbox retries; the SSRF policy is green.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: Site admins invite a partner, accept a code after previewing the partner, see links as active on both sides, open link detail, and rotate the shared secret. All admin endpoints are admin-only.

**Independent Test**: With two test sites (harness), invite from A, accept on B, both list the link as active with matching partner details; expired, reused or tampered codes are rejected and nothing is stored; non-admins (including category moderators) are denied.

### Tests for User Story 1 ⚠️

- [X] T033 [P] [US1] Write service specs `plugins/discourse-community-links/spec/services/community_links/link/invite_spec.rb` (code returned once, max-links refusal naming the limit, staff log entry) and `plugins/discourse-community-links/spec/services/community_links/link/accept_spec.rb` (preview stores nothing; expired/used/altered code, address mismatch, already linked, max links → refused with nothing stored; successful accept stores an active link with the secret)
- [X] T034 [P] [US1] Write `plugins/discourse-community-links/spec/requests/community_links/handshake_controller_spec.rb`: claim consumes the invitation atomically even when verification fails, 10/min/IP rate limit, response codes 200/410/409/422, verify endpoint answers only for the outstanding nonce (contracts/protocol-v1.md §3)
- [X] T035 [P] [US1] Write `plugins/discourse-community-links/spec/requests/community_links/admin/links_controller_spec.rb`: index/create/preview/accept/show/update/rotate-secret responses and codes per contracts/admin-api.md; `LinkSerializer` never includes secrets, token or digest; non-admin and moderator → 403/404 (US1 scenario 6, FR-007)
- [X] T036 [P] [US1] Write `plugins/discourse-community-links/spec/services/community_links/link/rotate_secret_spec.rb`: partner unreachable → 422 and nothing changes; success updates both sides and the previous secret stays valid for 24 h (US1 scenario 5)
- [X] T037 [P] [US1] Write `plugins/discourse-community-links/spec/integration/link_handshake_spec.rb` covering US1 scenarios 1–4 end to end using `partner_site_helper.rb`
- [X] T038 [P] [US1] Write QUnit component tests `plugins/discourse-community-links/test/javascripts/components/invite-form-test.gjs` (code shown once with the warning) and `plugins/discourse-community-links/test/javascripts/components/accept-form-test.gjs` (preview step, inline error rendering) per `.skills/discourse-writing-js-tests`
- [X] T039 [P] [US1] Write system spec `plugins/discourse-community-links/spec/system/admin_links_spec.rb` with page object `plugins/discourse-community-links/spec/system/page_objects/pages/admin_community_links.rb` (invite, accept, list, detail)

### Implementation for User Story 1

- [X] T040 [US1] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_invitations.rb` for data-model.md › `Invitation.link_id`, `Invitation.token_digest`, `Invitation.intended_host`, `Invitation.expires_at`, `Invitation.consumed_at`, `Invitation.created_by_id` (including the unique `token_digest` index)
- [X] T041 [US1] Implement model `plugins/discourse-community-links/app/models/community_links/invitation.rb` with the claim rule and single conditional `UPDATE` consumption defined for data-model.md › `Invitation.consumed_at` and `Invitation.expires_at`, and `has_many :invitations` on `plugins/discourse-community-links/app/models/community_links/link.rb`
- [X] T042 [P] [US1] Implement `plugins/discourse-community-links/lib/community_links/protocol/link_code.rb` (encode/decode `dcl1.` codes, reject malformed, `v ≠ 1`, or non-HTTPS `u` unless private-host approval is given) per contracts/protocol-v1.md §2
- [X] T043 [P] [US1] Implement `plugins/discourse-community-links/app/controllers/community_links/discovery_controller.rb` serving `SiteIdentity.discovery_document` publicly with 1 h cache, 404 when disabled (FR-008, contracts/protocol-v1.md §1)
- [X] T044 [US1] Implement service `plugins/discourse-community-links/app/services/community_links/link/invite.rb` (`Service::Base`; contract: `partner_url`, `display_name`, optional `handle`, `approve_private_host`; advisory-lock max-links check; creates pending `Link` with `Link.role` inviter and `Invitation` with `Invitation.token_digest` and `Invitation.intended_host`; returns the code; `StaffActionLogger#log_custom("community_link_invite", …)`) per `.skills/discourse-service-authoring`
- [X] T045 [US1] Implement service `plugins/discourse-community-links/app/services/community_links/link/preview_code.rb` (decode code, fetch partner discovery through `SafeFetcher` with optional private-host approval, return title/base URL/logo/site id, persist nothing) (FR-003)
- [X] T046 [US1] Implement handshake on the acceptor side in service `plugins/discourse-community-links/app/services/community_links/link/accept.rb` (Redis nonce with 10-min TTL, unsigned `POST` claim through `SafeFetcher`, store the active link with `Link.role` acceptor, `Link.partner_site_id`, `Link.handle`, secrets via `SecretBox`, staff log `community_link_accept`, map partner errors to translated messages)
- [X] T047 [US1] Implement `plugins/discourse-community-links/app/controllers/community_links/handshake_controller.rb` (`claim`: rate limit, atomic invitation consumption, uuid and `Invitation.intended_host` checks, verify callback through `SafeFetcher`, max-links, generate 32-byte secret and fingerprint key, activate link setting `Link.activated_at`, staff log; `verify`: Redis nonce check and delete) per contracts/protocol-v1.md §3 and research R3
- [X] T048 [P] [US1] Implement services `plugins/discourse-community-links/app/services/community_links/link/list.rb`, `plugins/discourse-community-links/app/services/community_links/link/show.rb` and `plugins/discourse-community-links/app/services/community_links/link/update.rb` (toggle `Link.allow_category_moderators` with staff log `community_link_toggle_category_moderators`; `Link.handle` only while pending)
- [X] T049 [US1] Implement rotation: service `plugins/discourse-community-links/app/services/community_links/link/rotate_secret.rb` (signed `rotate_secret` control call with the current secret; commit `Link.encrypted_previous_secret`, `Link.encrypted_secret`, `Link.secret_rotated_at` only on partner `200`; staff log) and `plugins/discourse-community-links/app/controllers/community_links/partner_controller.rb#control` handling `rotate_secret` on the receiving side (contracts/protocol-v1.md §7, FR-006)
- [X] T050 [P] [US1] Implement `plugins/discourse-community-links/app/serializers/community_links/link_serializer.rb` (partner title, address, logo, status, handle, bridges count, `Link.last_incoming_success_at`, `Link.last_outgoing_success_at`, `Link.allow_category_moderators`, `Link.approved_private_hosts`; never any `encrypted_*` field) (FR-005)
- [X] T051 [US1] Implement `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb` (`< Admin::AdminController`, `requires_plugin`) for index, create (201 + code), preview, accept (201 / 422), show, update; add routes to `plugins/discourse-community-links/config/routes.rb`
- [X] T052 [P] [US1] Add staff action log custom types (`community_link_invite`, `community_link_accept`, `community_link_rotate_secret`, `community_link_toggle_category_moderators`) translations to `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` (`admin.logs.staff_actions.actions`)
- [X] T053 [P] [US1] Implement admin plugin nav initializer `plugins/discourse-community-links/admin/assets/javascripts/discourse/initializers/community-links-admin-plugin-configuration-nav.js` ("Links", "Settings") and route map/templates for `adminPlugins.show.discourse-community-links` under `plugins/discourse-community-links/admin/assets/javascripts/discourse/` per `.skills/discourse-admin-ui`
- [X] T054 [US1] Implement links list component `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-list.gjs` (DPageHeader, `d-table`, status badge, empty state with "Invite a community" / "Accept a link code", category group moderation banner) per contracts/ui-contract.md
- [X] T055 [P] [US1] Implement FormKit modal `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/modal/community-links-invite.gjs` (address, display name, short handle, private-network checkbox only when `community_links_allow_private_hosts`; code shown once in read-only copyable field with the expiry warning)
- [X] T056 [P] [US1] Implement FormKit modal `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/modal/community-links-accept.gjs` (step 1 code, step 2 preview with logo `referrerpolicy="no-referrer"`, handle, private-host checkbox, "Link communities", inline translated errors)
- [X] T057 [US1] Implement link detail component `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-detail.gjs` (status header; "Settings" `AdminConfigAreaCard` with "Let category moderators manage bridges" toggle; "Rotate secret" action with confirm dialog; placeholders for bridges, suggestions, private hosts and removal filled by later stories)
- [X] T058 [P] [US1] Add all US1 client strings (sentence case, placeholders) to `plugins/discourse-community-links/config/locales/client.en.yml` and BEM styles for list, modals and detail to `plugins/discourse-community-links/assets/stylesheets/community-links.scss`

**Checkpoint**: US1 is fully usable and testable on its own: two sites can be linked and the secret rotated.

---

## Phase 4: User Story 2 - Bridge a category and mirror new conversations (Priority: P1)

**Goal**: Bridge managers propose and accept bridges. New topics and replies in the bridged tree are mirrored in the chosen direction with author attribution and a "via <partner>" badge. Recent topics are backfilled and subcategories are mapped.

**Independent Test**: With an active link, propose and accept a two-way bridge, create a topic on A and a reply on B; both sites show the same posts in the same order with correct attribution and badges.

**Depends on**: US1 (an active link).

### Tests for User Story 2 ⚠️

- [X] T059 [P] [US2] Write bridge service specs `plugins/discourse-community-links/spec/services/community_links/bridge/propose_spec.rb` and `plugins/discourse-community-links/spec/services/community_links/bridge/accept_spec.rb`: only offered partner categories; moderator allowed only when the link allows category moderators; one live bridge per category; nothing mirrored before accept; staff log entries (US2 scenario 1, FR-009, FR-010)
- [X] T060 [P] [US2] Write `plugins/discourse-community-links/spec/lib/community_links/eligibility_spec.rb`: whispers, hidden posts, small actions, moderator actions, PMs, deleted posts and subcategories more restrictive than the root are never eligible; payload built from the audience's viewpoint with only visible tags (US2 scenario 8, FR-017)
- [X] T061 [P] [US2] Write applier specs `plugins/discourse-community-links/spec/lib/community_links/appliers/topic_created_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/appliers/post_created_spec.rb`: creates content in the mapped category with notifications and search indexing (not import mode); skips per-user limits but enforces watched words and `max_post_length` (rejection recorded); never uses partner `cooked`; reply to locally originated topic is appended to it (FR-020..FR-024)
- [X] T062 [P] [US2] Write `plugins/discourse-community-links/spec/integration/scope_security_spec.rb`: deliveries targeting a private category, a PM, an unrelated topic or another bridge's topic are `rejected` and change nothing; `send_only` side rejects incoming content (FR-011, FR-019, SC-006, US2 scenario 4)
- [X] T063 [P] [US2] Write `plugins/discourse-community-links/spec/lib/community_links/category_mapper_spec.rb`: missing subcategory created under the mirrored category with the root's `category_groups` and moderation groups; beyond `max_category_nesting` or 50 auto-created → filed in deepest mapped ancestor (US2 scenario 6, FR-012)
- [X] T064 [P] [US2] Write `plugins/discourse-community-links/spec/jobs/community_links/backfill_bridge_spec.rb`: exactly N most recent topics incl. closed, excl. deleted, eligible posts only, in the bridge's send direction; N = 0 disables (US2 scenario 5, FR-015)
- [X] T065 [P] [US2] Write `plugins/discourse-community-links/spec/integration/mirror_new_conversations_spec.rb`: topic on A appears on B with attribution and badge; reply on B is appended to A's topic in the same position with the author notified; a topic already on one bridge stays on it (US2 scenarios 2, 3, 7; FR-013, FR-029)
- [X] T066 [P] [US2] Write QUnit tests `plugins/discourse-community-links/test/javascripts/components/category-bridges-section-test.gjs` (visibility by permission, propose form, incoming proposal accept/decline) and `plugins/discourse-community-links/test/javascripts/components/via-badge-test.gjs`

### Implementation for User Story 2

- [X] T067 [US2] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_bridges.rb` for data-model.md › `Bridge.link_id`, `Bridge.uuid`, `Bridge.category_id`, `Bridge.partner_category_id`, `Bridge.partner_category_name`, `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_side`, `Bridge.paused_by_side`, `Bridge.moderators_group_id`, `Bridge.proposed_by_id`, `Bridge.accepted_by_id`, `Bridge.accepted_at`, `Bridge.paused_at`, `Bridge.removed_at`, `Bridge.backfill_completed_at` (incl. unique `(link_id, uuid)` and partial unique `category_id` where status ≠ removed)
- [X] T068 [P] [US2] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_category_mappings.rb` for data-model.md › `CategoryMapping.bridge_id`, `CategoryMapping.local_category_id`, `CategoryMapping.partner_category_id`, `CategoryMapping.created_locally_by_bridge`
- [X] T069 [P] [US2] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_mirrored_topics_and_posts.rb` for data-model.md › `MirroredTopic.bridge_id`, `MirroredTopic.topic_id`, `MirroredTopic.origin_local`, `MirroredTopic.origin_topic_id`, `MirroredTopic.state`, `MirroredTopic.closed_by_bridge`, `MirroredTopic.last_sent_sequence`, `MirroredTopic.last_applied_sequence`, `MirroredTopic.ended_at` and `MirroredPost.bridge_id`, `MirroredPost.mirrored_topic_id`, `MirroredPost.post_id`, `MirroredPost.origin_local`, `MirroredPost.origin_post_id`, `MirroredPost.remote_author_id`
- [X] T070 [P] [US2] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_remote_authors.rb` for data-model.md › `RemoteAuthor.link_id`, `RemoteAuthor.partner_user_id`, `RemoteAuthor.partner_username`, `RemoteAuthor.partner_name`, `RemoteAuthor.partner_avatar_url`, `RemoteAuthor.partner_profile_url`, `RemoteAuthor.shadow_user_id`, `RemoteAuthor.matched_user_id`, `RemoteAuthor.match_state`, `RemoteAuthor.last_fingerprint`, `RemoteAuthor.avatar_refreshed_at`, `RemoteAuthor.last_seen_at`
- [X] T071 [US2] Implement models `plugins/discourse-community-links/app/models/community_links/bridge.rb` (enums for data-model.md › `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_side`, `Bridge.paused_by_side`; `allows_send?`/`allows_receive?`; validations listed in §3) and `plugins/discourse-community-links/app/models/community_links/category_mapping.rb`
- [X] T072 [P] [US2] Implement models `plugins/discourse-community-links/app/models/community_links/mirrored_topic.rb` (enum data-model.md › `MirroredTopic.state` with its transitions; `next_sequence!` incrementing `MirroredTopic.last_sent_sequence` under row lock) and `plugins/discourse-community-links/app/models/community_links/mirrored_post.rb`
- [X] T073 [P] [US2] Implement model `plugins/discourse-community-links/app/models/community_links/remote_author.rb` (enum data-model.md › `RemoteAuthor.match_state`; `effective_user` per the "Effective local author" rule in §7; `RemoteAuthor.partner_profile_url` must be on the partner base host)
- [X] T074 [P] [US2] Add Fabricators `plugins/discourse-community-links/spec/fabricators/bridge_fabricator.rb`, `plugins/discourse-community-links/spec/fabricators/mirrored_topic_fabricator.rb`, `plugins/discourse-community-links/spec/fabricators/mirrored_post_fabricator.rb`, `plugins/discourse-community-links/spec/fabricators/remote_author_fabricator.rb`
- [X] T075 [US2] Register category custom field `community_links_offerable` (boolean) in `plugins/discourse-community-links/plugin.rb` and implement `plugins/discourse-community-links/app/services/community_links/category/set_offerable.rb`; implement offered-categories endpoint `plugins/discourse-community-links/app/controllers/community_links/partner_controller.rb#offered_categories` (signed, only offerable categories without a live bridge) per contracts/protocol-v1.md §6
- [X] T076 [US2] Implement bridge services `plugins/discourse-community-links/app/services/community_links/bridge/list_for_category.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/fetch_offered_categories.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/decline.rb` (each sends the matching `bridge.*` control delivery through the outbox, writes `Bridge.status`/`Bridge.accepted_at`/`Bridge.accepted_by_id`, logs staff actions; accept inserts the root `CategoryMapping` and enqueues backfill)
- [X] T077 [US2] Implement control appliers `plugins/discourse-community-links/lib/community_links/appliers/bridge_control.rb` for `bridge.proposed`, `bridge.accepted`, `bridge.declined` (stores inverse `Bridge.direction`, `Bridge.proposed_by_side` partner; rejects targets not offered)
- [X] T078 [US2] Implement `plugins/discourse-community-links/lib/community_links/eligibility.rb` (audience-viewpoint filter per research R6) and `plugins/discourse-community-links/lib/community_links/bridge_resolver.rb` (nearest bridged ancestor at first mirror; existing `MirroredTopic.topic_id` row wins, FR-013)
- [X] T079 [US2] Implement payload builders `plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb` (refs, author block without email, category path, upload list, `topic.created`, `post.created`, `topic.snapshot`, `post.positioned`) per contracts/protocol-v1.md §5.1–5.2
- [X] T080 [US2] Implement outgoing capture in `plugins/discourse-community-links/lib/community_links/event_capture.rb` and register `on(:topic_created)`, `on(:post_created)` hooks in `plugins/discourse-community-links/plugin.rb` (no-op when disabled or `EchoGuard.active?`), plus job `plugins/discourse-community-links/app/jobs/regular/community_links/build_outgoing.rb` that builds payloads from fresh DB state after commit and creates `MirroredTopic`/`MirroredPost` rows with `MirroredTopic.origin_local` true (research R5)
- [X] T081 [US2] Implement `plugins/discourse-community-links/lib/community_links/category_mapper.rb` (walk/create `CategoryMapping` rows, copy root permissions and moderation groups, set `CategoryMapping.created_locally_by_bridge`, enforce limits from research R14)
- [X] T082 [US2] Implement shadow-account resolver `plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb`: find or create `RemoteAuthor` by `RemoteAuthor.partner_user_id`; create staged, inactive, approved shadow user with `UserNameSuggester` username `<partner-username>.<link-handle>`, partner display name, no email; update `RemoteAuthor.last_seen_at`; map `origin` = own site back to a local user only if that user already authored on the bridge (FR-027, research R9, contracts/protocol-v1.md §5.1)
- [X] T083 [US2] Implement `plugins/discourse-community-links/lib/community_links/content_guard.rb` (author-independent checks: `WordWatcher` block list, `SiteSetting.max_post_length`, title length rules; tags only if they exist locally and are allowed) (FR-022)
- [X] T084 [US2] Implement appliers `plugins/discourse-community-links/lib/community_links/appliers/topic_created.rb`, `plugins/discourse-community-links/lib/community_links/appliers/post_created.rb` and `plugins/discourse-community-links/lib/community_links/appliers/topic_snapshot.rb` using `PostCreator` with `skip_validations`/`skip_guardian`, clamped `created_at`, scope resolution only through bridge rows or the mapped tree, recording `MirroredTopic`/`MirroredPost` rows with `MirroredPost.remote_author_id` (FR-019..FR-024)
- [X] T085 [US2] Implement ordering authority applier `plugins/discourse-community-links/lib/community_links/appliers/post_positioned.rb` (set `posts.sort_order` on the non-origin side) and emit `post.positioned` from the origin side after applying a reply in `plugins/discourse-community-links/lib/community_links/appliers/post_created.rb` (research R7, SC-003)
- [X] T086 [US2] Implement `plugins/discourse-community-links/app/jobs/regular/community_links/backfill_bridge.rb` (latest `community_links_backfill_topics` topics as `topic.snapshot`, sets `Bridge.backfill_completed_at`) (FR-015)
- [X] T087 [US2] Implement `plugins/discourse-community-links/app/controllers/community_links/category_bridges_controller.rb` (list, offered categories with 502 on partner failure, propose 201, accept, decline 204, set offerable 204) and routes in `plugins/discourse-community-links/config/routes.rb` per contracts/admin-api.md
- [X] T088 [P] [US2] Implement serializers `plugins/discourse-community-links/app/serializers/community_links/bridge_serializer.rb` and the `PostSerializer#community_link_via` addition (preloaded per topic view to avoid N+1) and `CategorySerializer#community_links_offerable` in `plugins/discourse-community-links/plugin.rb`
- [X] T089 [P] [US2] Augment frontend types in `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts` (`PostFields.community_link_via?`, `CategoryFields.community_links_offerable?`) following `plugins/discourse-topic-voting/assets/javascripts/discourse/model-types.ts`
- [X] T090 [US2] Implement category settings section `plugins/discourse-community-links/assets/javascripts/discourse/connectors/category-custom-settings/community-links.gjs` and component `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-category-bridges.gjs` (offerable toggle, bridges list, incoming proposals with Accept/Decline, FormKit "Bridge with a partner" form, ancestor-bridge warning) per contracts/ui-contract.md
- [X] T091 [P] [US2] Implement `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-via-badge.gjs` and register it via a post-meta transformer/outlet in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links-post-decorations.js` (FR-029)
- [X] T092 [P] [US2] Add bridge cards (category, partner category, direction, status) to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-detail.gjs`
- [X] T093 [P] [US2] Add US2 client/server strings and staff log types (`community_link_bridge_propose`, `community_link_bridge_accept`, `community_link_bridge_decline`) to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`, and styles to `plugins/discourse-community-links/assets/stylesheets/community-links.scss`
- [X] T094 [US2] Write system spec `plugins/discourse-community-links/spec/system/category_bridges_spec.rb` with page object `plugins/discourse-community-links/spec/system/page_objects/components/category_bridges.rb` (propose, accept incoming proposal, badge visible on mirrored post)

**Checkpoint**: US1 + US2 form the MVP: linked sites mirror new conversations both ways.

---

## Phase 5: User Story 3 - Keep edits, status and moves in sync (Priority: P2)

**Goal**: Edits (raw, title, tags), status changes (close, pin, unlist, archive), deletions/recoveries and moves within, out of and back into the tree are reflected on the other site in sender order.

**Independent Test**: On a bridged topic, perform each change on one site and verify the other site's copy matches.

**Depends on**: US2.

### Tests for User Story 3 ⚠️

- [X] T095 [P] [US3] Write applier specs `plugins/discourse-community-links/spec/lib/community_links/appliers/post_edited_spec.rb`, `plugins/discourse-community-links/spec/lib/community_links/appliers/topic_edited_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/appliers/topic_status_changed_spec.rb` (re-cooked locally; tags limited to existing allowed ones; actor authorisation per contracts/protocol-v1.md §5.2)
- [X] T096 [P] [US3] Write `plugins/discourse-community-links/spec/integration/sync_changes_spec.rb`: edit, close, pin, unlist, archive, delete, recover, move within the tree, move out (partner copy closed + left notice, nothing more sent) and move back (resumes and catches up) (US3 scenarios 1–4, FR-016, FR-018)
- [X] T097 [P] [US3] Write `plugins/discourse-community-links/spec/integration/ordering_spec.rb`: out-of-order deliveries applied in sequence; missing parent retried 10 × 30 s then `failed` (US3 scenario 5, FR-025)

### Implementation for User Story 3

- [X] T098 [US3] Extend `plugins/discourse-community-links/lib/community_links/event_capture.rb` and `plugins/discourse-community-links/plugin.rb` with `on(:post_edited)`, `on(:topic_category_changed)`, `on(:post_destroyed)`, `on(:post_recovered)`, `on(:topic_destroyed)`, `on(:topic_recovered)`, `on(:post_moved)` and `add_model_callback(:topic, :after_commit)` for closed/pinned/visible/archived changes (research R5)
- [X] T099 [US3] Extend `plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb` with `topic.edited`, `post.edited`, `topic.status_changed`, `topic.left_bridge`, `post.deleted`, `post.recovered`
- [X] T100 [P] [US3] Implement appliers `plugins/discourse-community-links/lib/community_links/appliers/post_edited.rb` and `plugins/discourse-community-links/lib/community_links/appliers/topic_edited.rb` (`PostRevisor#revise!` with `skip_validations`, `bypass_rate_limiter`; in-tree move via `CategoryMapper`; `ContentGuard` checks)
- [X] T101 [P] [US3] Implement applier `plugins/discourse-community-links/lib/community_links/appliers/topic_status_changed.rb` (`TopicStatusUpdater` with the mapped acting account)
- [X] T102 [P] [US3] Implement applier `plugins/discourse-community-links/lib/community_links/appliers/post_deleted_recovered.rb` (`PostDestroyer` / `#recover`; first post ⇒ topic)
- [X] T103 [US3] Implement leave/rejoin: applier `plugins/discourse-community-links/lib/community_links/appliers/topic_left_bridge.rb` (set `MirroredTopic.state` `left`, close copy and set `MirroredTopic.closed_by_bridge`) and the sender-side rejoin in `plugins/discourse-community-links/app/jobs/regular/community_links/build_outgoing.rb` (state back to `mirrored`, emit `topic.snapshot`; receiver reopens when `MirroredTopic.closed_by_bridge`) (FR-018)
- [X] T104 [P] [US3] Implement `TopicViewSerializer#community_link_notice` (for `left` and `ended` states, using `MirroredTopic.ended_at`) in `plugins/discourse-community-links/plugin.rb`, the `TopicFields` augmentation in `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts`, and component `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-notice.gjs` rendered via an above-posts outlet connector (left-state text "This conversation is no longer shared with {partner}.")

**Checkpoint**: Mirrored copies stay identical through edits, status changes and moves.

---

## Phase 6: User Story 4 - One person, one identity (Priority: P2)

**Goal**: Shadow accounts show partner name, avatar and a "Member of <partner>" profile card. People with accounts on both sites can confirm a fingerprint-based match and get their mirrored posts attributed to their local account.

**Independent Test**: Mirror a post from a remote author with no local account → one shadow is created and reused; mirror from an author with a confirmed matching local account → attributed to that account.

**Depends on**: US2.

### Tests for User Story 4 ⚠️

- [X] T105 [P] [US4] Write `plugins/discourse-community-links/spec/lib/community_links/identity/author_resolver_spec.rb`: shadow created once and reused; username normalised and suffixed on collision/invalid characters; no email, staged, cannot log in; name/avatar refreshed (US4 scenarios 1–2)
- [X] T106 [P] [US4] Write `plugins/discourse-community-links/spec/services/community_links/identity_match/confirm_spec.rb` (plus `decline`, `undo`, `start` in the same directory): proposal notification sent once; confirm reattributes existing posts and future posts; decline never re-asks; undo reverts to shadow; staff and admins also need confirmation; suspended/silenced users cannot confirm and fall back to shadow (US4 scenarios 3–5, FR-028)
- [X] T107 [P] [US4] Write `plugins/discourse-community-links/spec/lib/community_links/identity/fingerprint_spec.rb`: per-link HMAC differs across links for the same email; backfill on activation excludes staged/shadow users; updated on email change; email never appears in any outgoing payload
- [X] T108 [P] [US4] Write QUnit test `plugins/discourse-community-links/test/javascripts/components/identity-matches-test.gjs` (preferences list actions) and system spec `plugins/discourse-community-links/spec/system/user_card_member_of_spec.rb` ("Member of <partner>" with external link, no message/follow buttons)

### Implementation for User Story 4

- [X] T109 [US4] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_email_fingerprints.rb` for data-model.md › `EmailFingerprint.link_id`, `EmailFingerprint.user_id`, `EmailFingerprint.fingerprint` (unique `(link_id, user_id)`, index `(link_id, fingerprint)`, `updated_at` only)
- [X] T110 [US4] Implement model `plugins/discourse-community-links/app/models/community_links/email_fingerprint.rb` and `plugins/discourse-community-links/lib/community_links/identity/fingerprint.rb` (HMAC-SHA256 with the link's fingerprint key over the normalised primary email, per data-model.md › `EmailFingerprint.fingerprint`)
- [X] T111 [US4] Implement job `plugins/discourse-community-links/app/jobs/regular/community_links/sync_fingerprints.rb` (batch backfill with `find_each` on link activation, excluding staged users) and the `on(:user_updated)` email-change hook in `plugins/discourse-community-links/plugin.rb`; enqueue backfill from the activation paths in `plugins/discourse-community-links/app/controllers/community_links/handshake_controller.rb` and `plugins/discourse-community-links/app/services/community_links/link/accept.rb`
- [X] T112 [US4] Add `email_fingerprint` to the author block in `plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb` and extend `plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb` to store `RemoteAuthor.last_fingerprint`, refresh `RemoteAuthor.partner_name`/`RemoteAuthor.partner_avatar_url` (avatar imported at most daily, tracked by `RemoteAuthor.avatar_refreshed_at`), and propose matches (`RemoteAuthor.match_state` none → proposed, set `RemoteAuthor.matched_user_id`, notify once)
- [X] T113 [US4] Implement services `plugins/discourse-community-links/app/services/community_links/identity_match/list.rb`, `plugins/discourse-community-links/app/services/community_links/identity_match/confirm.rb`, `plugins/discourse-community-links/app/services/community_links/identity_match/decline.rb`, `plugins/discourse-community-links/app/services/community_links/identity_match/undo.rb`, `plugins/discourse-community-links/app/services/community_links/identity_match/start.rb` following the match transitions for data-model.md › `RemoteAuthor.match_state`
- [X] T114 [US4] Implement job `plugins/discourse-community-links/app/jobs/regular/community_links/reattribute_posts.rb` (`PostOwnerChanger` for all `MirroredPost` rows of the remote author on the link, both directions)
- [X] T115 [US4] Implement `plugins/discourse-community-links/app/controllers/community_links/identity_matches_controller.rb` and routes in `plugins/discourse-community-links/config/routes.rb` per contracts/admin-api.md
- [X] T116 [P] [US4] Block login and email for shadow accounts (`User#shadow_community_link?` helper and login/email denial) in `plugins/discourse-community-links/lib/community_links/identity/shadow_user_extension.rb`, registered from `plugins/discourse-community-links/plugin.rb`
- [X] T117 [P] [US4] Implement `UserCardSerializer`/`UserSerializer#community_link_member_of` in `plugins/discourse-community-links/plugin.rb`, `UserFields` augmentation in `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts`, and user-card/profile connector `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-member-of.gjs` (`rel="noopener noreferrer nofollow"`, hide message/follow for shadows)
- [X] T118 [P] [US4] Implement notification rendering for match proposals in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links-notifications.js` and the preferences route/template `plugins/discourse-community-links/assets/javascripts/discourse/routes/preferences-community-links.js`, `plugins/discourse-community-links/assets/javascripts/discourse/templates/preferences/community-links.gjs` and component `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-identity-matches.gjs` ("This is me", "Not me", "Undo", "Find my posts on {partner}")
- [X] T119 [P] [US4] Add US4 strings to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`

**Checkpoint**: Remote authors are represented once per link, and shared members can claim their posts.

---

## Phase 7: User Story 5 - Moderation travels across sites (Priority: P2)

**Goal**: Each bridge has a partner-moderators group. Partner moderation actions on mirrored content are applied. Flags create review items on both sites, and resolution is synced.

**Independent Test**: As a moderator of the bridged category on B, delete a spam post on a mirrored topic → deleted on A; flag a mirrored post on A → review items on both sites; resolving one resolves both.

**Depends on**: US2 (moderation actions rely on US3's appliers; flags do not).

### Tests for User Story 5 ⚠️

- [X] T120 [P] [US5] Write `plugins/discourse-community-links/spec/lib/community_links/partner_moderators_spec.rb`: group created on accept as staff-visible, owner-less, unique `<category-slug>-partner-mods`, attached as category moderation group; shadows added/removed by `moderates_bridge`; matched local accounts only suggested until a bridge manager approves (US5 scenarios 3–4, FR-030)
- [X] T121 [P] [US5] Write `plugins/discourse-community-links/spec/integration/mirrored_flags_spec.rb`: flag on A creates review items on both; resolve on either side resolves the other with the same outcome and "Resolved on {site} by {username}"; no echo loop (US5 scenario 2, FR-032)
- [X] T122 [P] [US5] Write `plugins/discourse-community-links/spec/integration/partner_moderation_spec.rb`: partner moderator closes/deletes mirrored topic → applied; action targeting non-mirrored content → rejected; non-moderator actor on someone else's post → rejected (US5 scenarios 1, 5; SC-008)

### Implementation for User Story 5

- [X] T123 [US5] Generate migration `plugins/discourse-community-links/db/migrate/<timestamp>_create_community_links_partner_moderators_and_reviewables.rb` for data-model.md › `PartnerModerator.bridge_id`, `PartnerModerator.remote_author_id`, `PartnerModerator.state`, `PartnerModerator.decided_by_id` and `MirroredReviewable.bridge_id`, `MirroredReviewable.reviewable_id`, `MirroredReviewable.mirrored_post_id`, `MirroredReviewable.origin_local`, `MirroredReviewable.origin_reviewable_id`, `MirroredReviewable.resolved_remotely`
- [X] T124 [P] [US5] Implement models `plugins/discourse-community-links/app/models/community_links/partner_moderator.rb` (enum data-model.md › `PartnerModerator.state`; group membership kept in sync for `member`) and `plugins/discourse-community-links/app/models/community_links/mirrored_reviewable.rb`
- [X] T125 [US5] Implement `plugins/discourse-community-links/lib/community_links/partner_moderators.rb` (create/attach group via `CategoryModerationGroup` and store `Bridge.moderators_group_id`; process `moderates_bridge` from each author block and `author.moderator_changed`) and call it from bridge activation in `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` and `plugins/discourse-community-links/lib/community_links/appliers/bridge_control.rb`
- [X] T126 [US5] Add `moderates_bridge` to the author block in `plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb` and emit `author.moderator_changed` from `plugins/discourse-community-links/lib/community_links/event_capture.rb` on category moderation group membership changes
- [X] T127 [US5] Enforce actor authorisation (`moderates_bridge` via partner-moderators membership, or author for own posts/`closed`) in `plugins/discourse-community-links/lib/community_links/appliers/topic_status_changed.rb`, `plugins/discourse-community-links/lib/community_links/appliers/post_deleted_recovered.rb` and `plugins/discourse-community-links/lib/community_links/appliers/post_edited.rb` (FR-031)
- [X] T128 [US5] Implement flag sync: capture `on(:flag_created)` and `on(:reviewable_transitioned_to)` in `plugins/discourse-community-links/lib/community_links/event_capture.rb`, payloads `flag.created`/`flag.resolved` in `plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb`, and applier `plugins/discourse-community-links/lib/community_links/appliers/flags.rb` (create `ReviewableFlaggedPost` + score, transition with history note, use `MirroredReviewable.resolved_remotely` to avoid echo)
- [X] T129 [US5] Implement service `plugins/discourse-community-links/app/services/community_links/partner_moderator/decide.rb` (approve/dismiss, set `PartnerModerator.decided_by_id`, staff log) and the approve/dismiss actions in `plugins/discourse-community-links/app/controllers/community_links/category_bridges_controller.rb`
- [X] T130 [P] [US5] Add "Partner moderator suggestions" card to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-detail.gjs` and suggestions to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-category-bridges.gjs`; add strings to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T131 [P] [US5] Register admin problem check `plugins/discourse-community-links/app/services/problem_check/community_links_group_moderation_disabled.rb` (warn when category group moderation is off while bridges exist) and the site-setting validator requiring `enable_category_group_moderation` in `plugins/discourse-community-links/lib/community_links/enabled_setting_validator.rb` (FR-039, edge case)

**Checkpoint**: Partner moderators can keep mirrored conversations clean from their own site.

---

## Phase 8: User Story 6 - Attachments survive (Priority: P2)

**Goal**: Uploads in mirrored posts are downloaded from approved hosts, stored locally and referenced locally. Failures leave the original link and are recorded.

**Independent Test**: Mirror a post with an image and a PDF; the receiving post references local copies and still renders when the partner is unreachable.

**Depends on**: US2.

### Tests for User Story 6 ⚠️

- [X] T132 [P] [US6] Write `plugins/discourse-community-links/spec/lib/community_links/upload_importer_spec.rb`: allowed host under size limit → stored as the local author, raw rewritten (`upload://` and absolute URLs), secure uploads and `authorized_extensions` honoured; disallowed host, too large, wrong type, timeout → original link kept + delivery warning; redirect to disallowed host or blocked IP → abandoned; private host only when approved; loopback/metadata never (US6 scenarios 1–4, FR-033..FR-036)
- [X] T133 [P] [US6] Write `plugins/discourse-community-links/spec/services/community_links/link/approve_private_hosts_spec.rb`: only partner base host or announced upload hosts accepted; 403 when `community_links_allow_private_hosts` is false; site settings unchanged; staff log entry
- [X] T134 [P] [US6] Write `plugins/discourse-community-links/spec/jobs/community_links/refresh_partner_descriptions_spec.rb`: title/logo/upload hosts updated; changed `site_id` reported and not applied; refresh never adds approved private hosts (FR-008, FR-035)

### Implementation for User Story 6

- [X] T135 [US6] Implement `plugins/discourse-community-links/lib/community_links/upload_importer.rb` (download via `SafeFetcher` with upload allow-list from `Link.partner_upload_hosts` and `Link.approved_private_hosts`, size cap from `community_links_max_upload_size_mb`, `UploadCreator#create_for(local_author.id)`, raw rewrite, warnings on `Delivery.warnings`) (research R15)
- [X] T136 [US6] Implement job `plugins/discourse-community-links/app/jobs/regular/community_links/import_uploads.rb` (deferred import for large posts, then revise with `skip_revision: true`) and call the importer from `plugins/discourse-community-links/lib/community_links/appliers/topic_created.rb`, `plugins/discourse-community-links/lib/community_links/appliers/post_created.rb`, `plugins/discourse-community-links/lib/community_links/appliers/post_edited.rb` and `plugins/discourse-community-links/lib/community_links/appliers/topic_snapshot.rb`; also import shadow avatars in `plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb`
- [X] T137 [US6] Implement service `plugins/discourse-community-links/app/services/community_links/link/approve_private_hosts.rb` (writes `Link.approved_private_hosts` only, staff log `community_link_approve_private_host`/`community_link_revoke_private_host`) and the `private-hosts` action in `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`
- [X] T138 [US6] Implement scheduled job `plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_partner_descriptions.rb` (daily, via `SafeFetcher`; updates `Link.partner_title`, `Link.partner_logo_url`, `Link.partner_upload_hosts`, `Link.partner_description_refreshed_at`; never touches `Link.approved_private_hosts`; reports `Link.partner_site_id` changes as errors)
- [X] T139 [P] [US6] Add the private-host approvals list to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-detail.gjs` (only when allowed) with strings in `plugins/discourse-community-links/config/locales/client.en.yml`

**Checkpoint**: Mirrored media is served locally and survives the partner going away.

---

## Phase 9: User Story 7 - Pause, remove a bridge, or unlink (Priority: P2)

**Goal**: Bridge managers pause, resume and remove bridges; site admins remove links. Removal is immediate, the partner is told, and mirrored topics remain with a "shared until" notice.

**Independent Test**: Pause → nothing applied; resume → held (≤ 7 days) changes arrive. Remove the link → partner notified, both show the notice, any later delivery rejected with 410.

**Depends on**: US2.

### Tests for User Story 7 ⚠️

- [X] T140 [P] [US7] Write `plugins/discourse-community-links/spec/services/community_links/bridge/pause_resume_remove_spec.rb`: paused bridge holds outgoing rows and rejects/defers incoming; resume delivers in order; held rows > 7 days dropped and reported; remove marks both sides removed, cancels pending/held rows, ends mirrored topics (US7 scenarios 1–2, FR-014)
- [X] T141 [P] [US7] Write `plugins/discourse-community-links/spec/services/community_links/link/remove_spec.rb` and `plugins/discourse-community-links/spec/integration/link_removal_spec.rb`: all bridges stop, pending deliveries cancelled, signed `link.removed` sent, every later inbox request 410 whatever its timestamp, rows accepted before removal may still apply, shadow accounts receive no new content and cannot log in, partner "gone" marks bridge/link removed (US7 scenarios 3–4, FR-037, FR-038, SC-005)

### Implementation for User Story 7

- [X] T142 [US7] Implement services `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/resume.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb` (set `Bridge.status`, `Bridge.paused_by_side`, `Bridge.paused_at`, `Bridge.removed_at`; on remove set `MirroredTopic.state` ended with `MirroredTopic.ended_at` and cancel non-terminal outgoing `Delivery.status`; send control deliveries; staff logs) and their actions in `plugins/discourse-community-links/app/controllers/community_links/category_bridges_controller.rb`
- [X] T143 [US7] Extend `plugins/discourse-community-links/lib/community_links/appliers/bridge_control.rb` with `bridge.paused`, `bridge.resumed`, `bridge.removed` and move held rows back to `pending` in order on resume in `plugins/discourse-community-links/lib/community_links/outbox.rb`
- [X] T144 [US7] Implement scheduled job `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire_held_deliveries.rb` (hourly, held > 7 days → `dropped`, per data-model.md › `Delivery.status` transitions)
- [X] T145 [US7] Implement service `plugins/discourse-community-links/app/services/community_links/link/remove.rb` (flip `Link.status` to removed with `Link.removed_at` and `Link.removed_by` local before anything else; remove all bridges; cancel pending deliveries; send signed `link.removed` best effort with 3 quick retries via job `plugins/discourse-community-links/app/jobs/regular/community_links/send_control.rb`; staff log) and the `DELETE` action in `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`
- [X] T146 [US7] Implement applier `plugins/discourse-community-links/lib/community_links/appliers/link_removed.rb` (`Link.removed_by` partner) and 410 handling (`link_gone` / `bridge_gone`) marking local link/bridge removed in `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb`
- [X] T147 [US7] Make mirrored topics read-only for remote authors once ended (reject any further content for `ended` `MirroredTopic.state`) in `plugins/discourse-community-links/app/jobs/regular/community_links/apply_incoming.rb`, and render the "This conversation was shared with {partner} until {date}." variant in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-notice.gjs` (FR-038)
- [X] T148 [P] [US7] Add Pause/Resume/Remove actions with confirm dialogs to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-category-bridges.gjs` and the "Remove link" danger-zone action to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-detail.gjs`; strings and staff log types (`community_link_remove`, `community_link_bridge_pause`, `community_link_bridge_resume`, `community_link_bridge_remove`) in `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`

**Checkpoint**: Sharing can be stopped instantly and safely.

---

## Phase 10: User Story 8 - Link activity and audit (Priority: P3)

**Goal**: Per-link activity page (daily in/out counts, failures with last error, median latency, last success each way, warnings) and complete staff action log coverage.

**Independent Test**: Generate successful and failing deliveries; verify counts, errors and median latency on the activity page and entries in the staff action log.

**Depends on**: Foundational deliveries; meaningful data needs US2.

### Tests for User Story 8 ⚠️

- [X] T149 [P] [US8] Write `plugins/discourse-community-links/spec/services/community_links/link/activity_spec.rb`: daily counts per direction/status, median latency via `percentile_cont(0.5)`, recent failures with last error, warnings, `days` bounded 1–30 (US8 scenario 1, FR-041)
- [X] T150 [P] [US8] Write `plugins/discourse-community-links/spec/integration/staff_action_log_spec.rb`: every link action (invite, accept, remove, rotate, host approval, toggle) and bridge action (propose, accept, decline, pause, resume, remove, partner moderator decision) writes a `UserHistory` custom entry with actor, link/bridge and time (US8 scenario 2, FR-040)
- [X] T151 [P] [US8] Write QUnit acceptance test `plugins/discourse-community-links/test/javascripts/acceptance/admin-link-activity-test.gjs` with pretender fixtures for the activity endpoint

### Implementation for User Story 8

- [X] T152 [US8] Implement service `plugins/discourse-community-links/app/services/community_links/link/activity.rb` (SQL aggregation over `Delivery.direction`, `Delivery.status`, `Delivery.queued_at`, `Delivery.completed_at`, `Delivery.last_error`, `Delivery.warnings` using the `(link_id, direction, created_at)` index) and the `activity` action in `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`
- [X] T153 [US8] Add a `community_links_delivery_latency` log line per completed delivery in `plugins/discourse-community-links/app/jobs/regular/community_links/apply_incoming.rb` and `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb` (quickstart.md §3)
- [X] T154 [US8] Implement activity screen `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-activity.gjs` and its admin route/template under `plugins/discourse-community-links/admin/assets/javascripts/discourse/` (7/14/30-day selector, daily table, medians, last success, recent failures `d-table`, warnings) per contracts/ui-contract.md
- [X] T155 [P] [US8] Audit that every custom staff action type is translated in `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`, adding any missing (`community_link_partner_moderator_decide`, host revoke) and activity strings

**Checkpoint**: All stories are independently functional and observable.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Performance, security review, documentation and lint.

- [X] T156 [P] Write `plugins/discourse-community-links/spec/integration/inbox_throughput_spec.rb` (1,200 signed deliveries over 60 s, p95 controller time < 50 ms, queue drained) and tune `plugins/discourse-community-links/app/controllers/community_links/inbox_controller.rb` if needed (SC-004, quickstart.md §3)
- [X] T157 [P] Add N+1 regression checks for topic view with mirrored posts (via badge, notice) in `plugins/discourse-community-links/spec/requests/topic_view_preload_spec.rb` (plan gate G10)
- [X] T158 [P] Add specs that serializers, logs and staff-log details never contain secrets, tokens or emails in `plugins/discourse-community-links/spec/integration/secret_hygiene_spec.rb` (FR-004, FR-028, research R10)
- [X] T159 Run the `security-review` and `/code-review` checks over the plugin and `lib/final_destination/ssrf_detector.rb`, fixing findings in place (CLAUDE.md › Security)
- [X] T160 [P] Update `plugins/discourse-community-links/README.md` with final settings, protocol summary, operational notes (queues, scheduled jobs, private hosts on hosted sites) and the two-site manual test from quickstart.md §2
- [X] T161 Run `pnpm lint:types` for `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts` and fix type errors
- [X] T162 Run the full validation from `specs/001-community-links/quickstart.md` §1 (`bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb`, `bin/rspec plugins/discourse-community-links/spec`, `bin/qunit plugins/discourse-community-links/test/javascripts`) and confirm the scenario → spec table is fully covered
- [X] T163 Run `bin/lint --fix` on all changed files under `plugins/discourse-community-links/` and `lib/final_destination/ssrf_detector.rb` before hand-off (CLAUDE.md › Commands)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. T015 (core SSRF) blocks T023 (`SafeFetcher`); T018/T019 block T020/T021; T020–T022 block T027; T026 blocks T029.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on US1 (active link required to propose bridges).
- **US3, US4, US5, US6, US7 (Phases 5–9)**: each depends on US2. Otherwise they are independent of each other, with these touchpoints:
  - US5's moderation-action authorisation (T127) edits appliers created in US3 (T100–T102). Do US3 first, or have US5 create those appliers if it runs before US3.
  - US6 (T136) and US4 (T112) both edit `author_resolver.rb`/appliers. Do them one after the other, not in parallel.
- **US8 (Phase 10)**: depends on Foundational; best after US2 so there is data. The staff-log spec (T150) covers actions from US1, US2, US5, US6 and US7.
- **Polish (Phase 11)**: after all desired stories.

### User Story Dependency Graph

```text
Setup → Foundational → US1 → US2 ─┬─→ US3 ──→ US5 (moderation actions)
                                  ├─→ US4
                                  ├─→ US5 (flags, groups)
                                  ├─→ US6
                                  ├─→ US7
                                  └─→ US8
                         all ──→ Polish
```

### Within Each User Story

- Tests first; they must fail before implementation.
- Migrations → models → lib/protocol → services → controllers/routes → serializers → frontend → strings/styles.
- Commit after each task or logical group.

### Parallel Opportunities

- Setup: T002–T007 in parallel after T001.
- Foundational: tests T009–T014 in parallel; T016, T017, T022–T025, T030, T031 in parallel once their prerequisites exist.
- After US2, US3/US4/US6/US7/US8 can be staffed in parallel, subject to the shared-file touchpoints above.
- All tasks marked [P] within a story touch different files.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T033 invite/accept service specs"
Task: "T034 handshake controller request spec"
Task: "T035 admin links controller request spec"
Task: "T036 rotate secret service spec"
Task: "T037 link handshake integration spec"
Task: "T038 QUnit invite/accept form tests"
Task: "T039 admin links system spec"

# Independent implementation files:
Task: "T042 link code encoder/decoder"
Task: "T043 discovery controller"
Task: "T050 LinkSerializer"
Task: "T055 invite modal" and "T056 accept modal"
```

## Parallel Example: User Story 2

```bash
Task: "T059 bridge service specs"  Task: "T060 eligibility spec"  Task: "T061 applier specs"
Task: "T062 scope security spec"   Task: "T063 category mapper spec"  Task: "T064 backfill spec"
# then migrations T068, T069, T070 together; models T072, T073 together; frontend T089, T091, T092 together
```

## Parallel Example: User Stories 3–7 (after US2)

```bash
Developer A: US3 (T095–T104) then US5 moderation authorisation (T127)
Developer B: US4 (T105–T119)
Developer C: US6 (T132–T139), after B has merged T112
Developer D: US7 (T140–T148)
Developer E: US8 (T149–T155)
```

---

## Implementation Strategy

### MVP First (US1 + US2)

1. Phase 1 Setup → Phase 2 Foundational (including the core SSRF policy).
2. Phase 3 US1 → **validate**: two sites linked, codes single-use, admin-only.
3. Phase 4 US2 → **validate**: two-way mirroring of new topics and replies with badges and backfill.
4. US1 alone is demonstrable (verified link), but the smallest release with user value is US1 + US2. Keep `community_links_enabled` off until US7 (instant stop) is in, because the spec says customers need it before turning the feature on.

### Incremental Delivery

1. MVP (US1 + US2) → internal dogfood between two staging sites.
2. US7 (pause/remove) → required before beta customers enable it.
3. US3 (sync) and US4 (identity) → close the drift and attribution gaps.
4. US5 (moderation) and US6 (attachments) → design-partner requirements (OpenGrid, Castell, Northwind).
5. US8 (activity/audit) → operability for GA.

### Notes

- [P] = different files, no dependency on incomplete tasks.
- Every applier resolves targets only through bridge rows or the mapped tree (FR-019); every applier spec includes an out-of-scope case.
- Do not change the JSON:API Kit (plan gate G5); the only core change is T015.
- Avoid vague tasks and same-file conflicts across [P] tasks.

### Implementation decisions (recorded during /speckit-implement)

Nobody was available for questions, so these choices were made during implementation:

- **Offerable toggle**: `SetOfferable` lives at `app/services/community_links/bridge/set_offerable.rb` (`CommunityLinks::Bridge::SetOfferable`) instead of `category/set_offerable.rb`, next to the other bridge services. The toggle has its own `PUT /community-links/categories/:id/offerable` endpoint and does not go through the category form save.
- **Category settings UI**: the section renders inside core's category FormKit form, so it does not nest a second `<Form>`. The propose flow (link → offered partner category → direction) is a FormKit modal (`components/modal/community-links-propose-bridge.gjs`).
- **File locations**: admin components live in `admin/assets/javascripts/admin/components/` (imported as `discourse/plugins/discourse-community-links/admin/components/...`), following other bundled plugins, instead of `admin/assets/javascripts/discourse/components/`. The preferences route is `assets/javascripts/discourse/routes/preferences/community-links.js`, which is where Ember resolves `preferences.community-links`.
- **Workspace registration**: the plugin is un-ignored in `.gitignore` and listed in `pnpm-workspace.yaml`, `pnpm-lock.yaml` and the root `tsconfig.json`, like other bundled plugins, so git, `pnpm lint:types` and the linters include it.
- **Topic status sync**: outgoing status changes hook the `topic_status_updated` event instead of a model callback, so staff and system changes are captured the same way.
- **Direction exemptions**: `post.positioned` and flag/review events are accepted on a `send_only` side, because they concern content that side published.
- **Paused bridges**: incoming content for a paused bridge is held (retried every 5 minutes) and dropped after the 7-day retry window, instead of being rejected.
- **Shadow accounts**: core requires an email for every user, so shadow accounts get a random address under the reserved `.invalid` TLD and have every email option set to never. `unstage!` raises for shadow accounts, which blocks claiming or logging into them, and Guardian denies private messages to them.
- **Protocol endpoints when disabled**: the site-to-site controllers use `requires_plugin` but rescue its error as `503` instead of `404`, so partners keep retrying while the feature is temporarily off. The discovery endpoint answers `404`.
- **Throughput spec**: `inbox_throughput_spec.rb` times all 1,200 signed inbox requests (p95 < 50 ms) and checks every one is stored and enqueued. It then drains one topic's deliveries; applying is covered by the applier and ordering specs.


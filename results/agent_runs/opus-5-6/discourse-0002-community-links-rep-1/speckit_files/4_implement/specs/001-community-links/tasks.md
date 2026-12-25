# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [partner-protocol.md](./contracts/partner-protocol.md), [site-interfaces.md](./contracts/site-interfaces.md), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan's constitution gate requires tests for each behaviour, and SC-004 and SC-005 depend on hostile-partner testing. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story so each can be built and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story in spec.md that the task serves
- R*n* means a decision in research.md; FR and SC numbers are in spec.md; "protocol rule *n*" is a numbered rule in contracts/partner-protocol.md
- `data-model.md: table.field` cites the canonical constraint for that field, which the task must implement as written there

## Conventions for every task

- Paths are from the repository root. `spec/...` and `lib/...` without a `plugins/` prefix are core.
- Load the matching skill in `.skills/` before starting: `discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-site-settings`.
- Do not change the JSON:API Kit, the service framework, ui-kit, ACL code or the plugin API. They have listed owners, and the plan needs no change to them.
- `plugin.rb`, `routes.rb`, the locale files and the client route maps are shared. Only tasks without [P] edit them, so [P] tasks list any strings they need in the story's registration task.

## Decisions made while generating tasks

Nobody was available to confirm these.

1. **US4 comes before US2 and US3.** All four are P1. The plan's delivery order builds removal before any content can cross.
2. **The signed delivery pipeline is foundational.** US4 must stop queued and in-progress deliveries, so the outbox, inbox and bridge tables exist before any story. No delivery type is registered until a story adds one.
3. **Creating topics and posts is in US2; everything after creation is in US3.** The initial copy and US2 scenarios 5 and 6 need new posts to cross. Safe text handling and shadow accounts therefore come in US2 as well.
4. **The `account_connections` table arrives in US2, its flow in US7.** Author resolution and authorisation read it from the start. Until US7, specs fabricate confirmed connections.
5. **File names not in the plan's tree** (for example `outbox.rb`, `fingerprint.rb`) follow its layout and may be renamed.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: A bundled plugin that loads, is tracked by git and is off by default

- [X] T001 Register the bundled plugin by adding `discourse-community-links` to `.gitignore` (as an exception to `/plugins/*`), `tsconfig.json`, `pnpm-workspace.yaml`, `translator.yml`, `.github/labeler.yml` and `config/official_plugins.json`, matching how neighbouring bundled plugins appear in each
- [X] T002 Create the plugin skeleton in `plugins/discourse-community-links/plugin.rb`, `plugins/discourse-community-links/lib/discourse_community_links/engine.rb`, `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/package.json`, `plugins/discourse-community-links/tsconfig.json` and `plugins/discourse-community-links/README.md`, with `enabled_site_setting :community_links_enabled`, the `DiscourseCommunityLinks` namespace and an admin route using the plugin show page (depends on T001)
- [X] T003 Define every setting in contracts/site-interfaces.md "Settings" in `plugins/discourse-community-links/config/settings.yml`, with names and descriptions in `plugins/discourse-community-links/config/locales/server.en.yml` and an empty `plugins/discourse-community-links/config/locales/client.en.yml`. Register the global setting `community_links_private_hosts` with `GlobalSetting.add_default` in `plugins/discourse-community-links/plugin.rb` (depends on T002)
- [X] T004 Add the FR-002 validator in `plugins/discourse-community-links/lib/discourse_community_links/enabled_validator.rb` and its spec in `plugins/discourse-community-links/spec/lib/enabled_validator_spec.rb`. Enabling without `enable_category_group_moderation` fails with a message naming that setting (depends on T003)

**Checkpoint**: The plugin loads with `LOAD_PLUGINS=1`, and its files show in `git status`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Proofs, safe network access, signatures and the delivery pipeline

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Prove first

- [X] T005 Build the two-site helper in `plugins/discourse-community-links/spec/support/two_sites.rb`, using `type: :multisite`, `test_multisite_connection` and WebMock routing between both databases, with a smoke spec in `plugins/discourse-community-links/spec/multisite/two_sites_spec.rb`. If this cannot work, use the recorded partner emulator from research.md "To prove first"
- [X] T006 [P] Check the other three assumptions in research.md "To prove first" as permanent specs in `plugins/discourse-community-links/spec/integration/core_assumptions_spec.rb`: staged users without an email serialise; `PostCreator` in an outer transaction with `skip_jobs` publishes nothing harmful before commit; the word joiner stops mentions, including near code, links and quotes. Record the outcome, and any fallback taken, in specs/001-community-links/research.md

### Network access

- [X] T007 Extract the address lookup in lib/final_destination/http.rb into an overridable method with no change in behaviour, and cover it in spec/lib/final_destination/http_spec.rb (R10)
- [X] T008 [P] Write table-driven address policy specs in `plugins/discourse-community-links/spec/lib/address_policy_spec.rb`: public, private, always-refused, IPv4-embedded and operator-blocked addresses, the `allow`, `deny` and range forms of `community_links_private_hosts`, and proof that `allowed_internal_hosts` is not consulted (FR-066, FR-067)
- [X] T009 [P] Write client specs in `plugins/discourse-community-links/spec/lib/partner_http_spec.rb`: undeclared hosts, redirects to private or undeclared hosts, a name whose address changes between check and connection, unencrypted access only for approved hosts, invalid certificates, and size and time limits (FR-065, FR-068)

### Tables and models

- [X] T010 Create `links`, `invites`, `link_keys` and `private_host_approvals` in `plugins/discourse-community-links/db/migrate/20261224233417_create_community_links_trust_tables.rb`, with all columns and unique indexes in data-model.md "Links and trust". Every table name starts with `community_links_`
- [X] T011 Create `bridges`, `mirrored_topics` and `mirrored_posts` in `plugins/discourse-community-links/db/migrate/20261224233418_create_community_links_content_tables.rb`, with the unique and partial indexes in data-model.md "Bridges" and "Mirrored content"
- [X] T012 Create `outbound_changes`, `inbound_deliveries`, `inbound_payloads` and `send_leases` in `plugins/discourse-community-links/db/migrate/20261224233419_create_community_links_traffic_tables.rb`, with the indexes in data-model.md "Traffic"
- [X] T013 Implement the trust models with specs in `plugins/discourse-community-links/spec/models/link_spec.rb` and fabricators in `plugins/discourse-community-links/spec/fabricators/community_links_fabricators.rb` (depends on T010):
  - `plugins/discourse-community-links/app/models/discourse_community_links/link.rb`: data-model.md: `links.public_id`, `links.status`, `links.suspended_reason`, `links.partner_identity`, `links.base_url`, `links.short_name`, `links.upload_hosts`, `links.pending_manifest`; and the link limit under a lock (FR-004)
  - `plugins/discourse-community-links/app/models/discourse_community_links/invite.rb`: data-model.md: `invites.encrypted_code_key`, `invites.purpose`, `invites.expires_at`, `invites.used_at`
  - `plugins/discourse-community-links/app/models/discourse_community_links/link_key.rb`: data-model.md: `link_keys.link_id`, `link_keys.encrypted_secret`, `link_keys.state`, `link_keys.expires_at`
  - `plugins/discourse-community-links/app/models/discourse_community_links/private_host_approval.rb`: data-model.md: `private_host_approvals.link_id`, `private_host_approvals.host`, `private_host_approvals.port`, `private_host_approvals.ip_range`, `private_host_approvals.status`
- [X] T014 Implement the content models, extending the same fabricators file (depends on T011, T013):
  - `plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb`: data-model.md: `bridges.public_id`, `bridges.direction`, `bridges.proposed_direction`, `bridges.status`, `bridges.local_accepted_at`, `bridges.partner_accepted_at`, `bridges.accepted_terms_digest`, `bridges.paused_locally`, `bridges.paused_remotely`, `bridges.category_id`; and the ancestor and descendant conflict check (FR-021)
  - `plugins/discourse-community-links/app/models/discourse_community_links/mirrored_topic.rb`: data-model.md: `mirrored_topics.bridge_id`, `mirrored_topics.topic_id`, `mirrored_topics.origin_identity`, `mirrored_topics.origin_topic_id`, `mirrored_topics.unshared_locally_at`, `mirrored_topics.unshared_remotely_at`, `mirrored_topics.sent_version`, `mirrored_topics.received_version`
  - `plugins/discourse-community-links/app/models/discourse_community_links/mirrored_post.rb`: data-model.md: `mirrored_posts.mirrored_topic_id`, `mirrored_posts.post_id`, `mirrored_posts.origin_identity`, `mirrored_posts.origin_post_id`, `mirrored_posts.state`, `mirrored_posts.sent_version`, `mirrored_posts.received_version`
  - Specs in `plugins/discourse-community-links/spec/models/bridge_spec.rb` and `plugins/discourse-community-links/spec/models/mirrored_content_spec.rb`
- [X] T015 Implement the traffic models, extending the same fabricators file, with specs in `plugins/discourse-community-links/spec/models/traffic_spec.rb` (depends on T012, T014):
  - `plugins/discourse-community-links/app/models/discourse_community_links/outbound_change.rb`: data-model.md: `outbound_changes.delivery_id`, `outbound_changes.stream_key`, `outbound_changes.subject_id`, `outbound_changes.actor_user_id`, `outbound_changes.status`, `outbound_changes.next_attempt_at`
  - `plugins/discourse-community-links/app/models/discourse_community_links/inbound_delivery.rb`: data-model.md: `inbound_deliveries.link_id`, `inbound_deliveries.delivery_id`, `inbound_deliveries.status`
  - `plugins/discourse-community-links/app/models/discourse_community_links/inbound_payload.rb`: data-model.md: `inbound_payloads.payload`
  - `plugins/discourse-community-links/app/models/discourse_community_links/send_lease.rb`: data-model.md: `send_leases.expires_at`

### Trust primitives

- [X] T016 Implement the address policy in `plugins/discourse-community-links/lib/discourse_community_links/address_policy.rb` until T008 passes (depends on T008, T013)
- [X] T017 Implement the partner client in `plugins/discourse-community-links/lib/discourse_community_links/partner_http.rb` as a subclass of `FinalDestination::HTTP`. It connects only to checked addresses, follows and rechecks redirects itself, and never puts the remote response body in an error (depends on T007, T016, T009)
- [X] T018 Implement purpose-specific encryption in `plugins/discourse-community-links/lib/discourse_community_links/secret_box.rb` with a spec in `plugins/discourse-community-links/spec/lib/secret_box_spec.rb`. An unreadable secret suspends the link with `secret_unreadable` (R9; depends on T013)
- [X] T019 [P] Implement the site UUID in `plugins/discourse-community-links/lib/discourse_community_links/site_identity.rb`, created once under a lock in `PluginStore`, with a spec in `plugins/discourse-community-links/spec/lib/site_identity_spec.rb`
- [X] T020 Implement request and response signatures in `plugins/discourse-community-links/lib/discourse_community_links/signature.rb` with a spec in `plugins/discourse-community-links/spec/lib/signature_spec.rb`. Cover reflection, reuse on another path, timestamp limits, an expired previous key, and identical results for unknown link, unknown key and bad signature (R8, FR-039; depends on T018, T019)

### Delivery pipeline

- [X] T021 [P] Write pipeline specs in `plugins/discourse-community-links/spec/services/delivery/pipeline_spec.rb` with a test-only delivery type. Cover order within a stream, a failing stream not blocking others, collapsing, batch limits, retry timing up to 7 days, duplicates, old and future dates, `429`, signed `410`, and `paused` (FR-042, FR-043, FR-076)
- [X] T022 [P] Write inbox request specs in `plugins/discourse-community-links/spec/requests/partner/inboxes_controller_spec.rb`. Cover authentication before any body use, the 2 MB limit, the per-link rate limit, a `login_required` site, and 404 while the plugin is off (FR-001)
- [X] T023 Implement outbox writing in `plugins/discourse-community-links/lib/discourse_community_links/outbox.rb`. It collapses pending changes, stores no content and enqueues the sender with `DB.after_commit` (R1, R2; depends on T015)
- [X] T024 Implement `plugins/discourse-community-links/app/services/discourse_community_links/delivery/compose.rb` with a registry of composers by change type. Each composer reads current state at send time and returns a payload, a replacement type or a drop reason (FR-026; depends on T023)
- [X] T025 Implement `plugins/discourse-community-links/app/services/discourse_community_links/delivery/send_batch.rb` and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/send_changes.rb`: one sender per link under `DistributedMutex`, a lease with status reread before each request, 50 changes or 1 MB per request, no HTTP in a transaction, and results recorded per item (R2, R6; depends on T024, T017, T020)
- [X] T026 Implement the shared partner controller in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/base_controller.rb`: no cookies or current user, `login_required` skipped, size then signature then rate limit, and signed responses (depends on T020)
- [X] T027 Implement `plugins/discourse-community-links/app/services/discourse_community_links/delivery/receive.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/inboxes_controller.rb`, storing payloads and answering per item, with the route in `plugins/discourse-community-links/config/routes.rb` (R3; depends on T026, T015)
- [X] T028 Implement `plugins/discourse-community-links/app/services/discourse_community_links/delivery/apply.rb`, the handler registry and strict field checks in `plugins/discourse-community-links/app/services/discourse_community_links/apply/base.rb`, and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/apply_deliveries.rb`. Take the topic lock and `FOR SHARE` link and bridge locks, repeat protocol rules 1 to 6 on every apply, run in the capture-suppressing marker, delete the payload, and queue a `receipt` for rejections (R5, R6; depends on T027, T023)
- [X] T029 Add the every-minute safety net in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/process_due_deliveries.rb` with a spec in `plugins/discourse-community-links/spec/jobs/process_due_deliveries_spec.rb` (depends on T025, T028)
- [X] T030 Build the hostile partner helper in `plugins/discourse-community-links/spec/support/hostile_partner.rb`: it holds a valid key and can send any delivery. Prove it in `plugins/discourse-community-links/spec/integration/hostile_partner_spec.rb` against protocol rules 1, 2, 3, 5 and 6 with the test-only type (depends on T028, T005)

**Checkpoint**: Two fabricated, linked sites exchange signed test deliveries in order, and forbidden ones are rejected

---

## Phase 3: User Story 1 - Link two communities (Priority: P1)

**Goal**: Two admins link their sites with a one-time code. Nothing is shared yet.

**Independent Test**: Link two test sites with a code. Both show the link as active and no content has crossed.

### Tests for User Story 1

- [X] T031 [P] [US1] Write handshake specs in `plugins/discourse-community-links/spec/lib/handshake_spec.rb`: both sides derive the same secret, neither code nor secret appears in any message or log, and altered messages fail (FR-007)
- [X] T032 [P] [US1] Write request specs for the manifest and handshake endpoints in `plugins/discourse-community-links/spec/requests/partner/handshakes_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/partner/manifests_controller_spec.rb`: exact manifest fields, used, expired, cancelled and wrong-site codes, own or already linked identity, and rate limits (FR-005, FR-010)
- [X] T033 [P] [US1] Write admin request specs in `plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/admin/hosts_controller_spec.rb`: non-admins refused for every action, the code returned once, secrets never serialised, and no contact with a private host before approval (FR-003, FR-008)
- [X] T034 [P] [US1] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/linking_spec.rb` covering acceptance scenarios 1 to 5, simultaneous linking, and a changed base URL or identity suspending the link (FR-011)
- [X] T035 [P] [US1] Write the system spec in `plugins/discourse-community-links/spec/system/admin_links_spec.rb` with a page object in `plugins/discourse-community-links/spec/system/page_objects/pages/community_links_admin.rb`: invite, preview, approve a host, confirm and cancel, by keyboard

### Implementation for User Story 1

- [X] T036 [US1] Implement code format, X25519 exchange, HKDF labels and MACs in `plugins/discourse-community-links/lib/discourse_community_links/handshake.rb`, following contracts/partner-protocol.md "Handshake" (R7)
- [X] T037 [US1] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/manifests_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/manifest_serializer.rb` with only the contract's fields, and `plugins/discourse-community-links/app/services/discourse_community_links/link/fetch_manifest.rb` to read a partner's manifest through `PartnerHttp` and reject unsupported protocol versions
- [X] T038 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/invite.rb`: normalise the base URL, enforce the link limit, choose a unique short name and return the code once (depends on T036)
- [X] T039 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/approve_host.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/link/revoke_host.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/hosts_controller.rb`. Show the host and resolved range first, and store the explicit choice in data-model.md: `private_host_approvals.allow_http` (FR-066, FR-068)
- [X] T040 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/preview.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/link/accept.rb`. Preview reports private hosts awaiting approval without contacting them (FR-006; depends on T037, T039, T036)
- [X] T041 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/confirm_handshake.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/handshakes_controller.rb`. The callback goes to the invited base URL, and the invite is used up under a row lock (depends on T040, T038)
- [X] T042 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_manifest.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/link/confirm_identity.rb`, `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/refresh_manifests.rb` and the `manifest.changed` composer and handler in `plugins/discourse-community-links/app/services/discourse_community_links/apply/manifest_changed.rb`. New private hosts only create `requested` approvals and notify admins with `GroupMessage` (FR-011; depends on T037, T039)
- [X] T043 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/remove.rb` for pending links only: cancel the invitation and destroy its key. US4 extends it to active links
- [X] T044 [US1] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb` for list, details, invite, preview, accept, cancel and confirm-identity (depends on T041, T042, T043)
- [X] T045 [US1] Register US1 routes in `plugins/discourse-community-links/config/routes.rb`, the admin route map in `plugins/discourse-community-links/admin/assets/javascripts/admin/discourse-community-links-route-map.js`, US1 strings in `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`, and the staff log entries `link_invited`, `link_accepted`, `identity_confirmed`, `host_approved` and `host_revoked` (FR-074; depends on T044)
- [X] T046 [P] [US1] Build the link list with its empty state in `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links.js` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links/index.gjs`, showing all FR-008 columns (depends on T045)
- [X] T047 [P] [US1] Build the FormKit invite and accept flows in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/invite-form.gjs` and `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/accept-form.gjs`, with one-time code display, partner preview and host approval (depends on T045)
- [X] T048 [P] [US1] Build link details in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links/show.gjs`, with private hosts and any identity change awaiting confirmation (depends on T045)

**Checkpoint**: Two sites can be linked end to end. No content can cross.

---

## Phase 4: User Story 4 - Stop sharing immediately (Priority: P1)

**Goal**: Either admin removes a link and nothing crosses from that moment. Copies stay, with a notice.

**Independent Test**: Remove a link while deliveries are queued on both sides, using fabricated bridges and mirrored topics. Nothing further is applied on the removing site and the notices appear.

### Tests for User Story 4

- [X] T049 [P] [US4] Write concurrency specs in `plugins/discourse-community-links/spec/integration/link_removal_concurrency_spec.rb`: removal during a send, during an apply, and with queued changes on both sides leaves zero later sends or applies (FR-070, SC-006)
- [X] T050 [P] [US4] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/link_removal_spec.rb`: partner notified, partner unreachable, partner told by signed `410`, unsigned `410` ignored, and key and host approvals destroyed after delivery or 7 days (FR-071, FR-073)
- [X] T051 [P] [US4] Write the system spec in `plugins/discourse-community-links/spec/system/link_removal_spec.rb`: confirmation dialog, and the "shared with … until …" notice on a mirrored topic (FR-072)

### Implementation for User Story 4

- [X] T052 [US4] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridge/end_bridge.rb`, the shared step that marks a bridge removed, deletes its waiting payloads and pending changes, and sets `ended_at` on its mirrored topics
- [X] T053 [US4] Extend `plugins/discourse-community-links/app/services/discourse_community_links/link/remove.rb` to active links as in plan.md "Removing a link": `FOR UPDATE` locks, every bridge ended, only the signed notice queued, and live send leases awaited before confirming (depends on T052)
- [X] T054 [US4] Implement the `link.removed` composer and `plugins/discourse-community-links/app/services/discourse_community_links/apply/link_removed.rb`, and mark the link removed on a signed `410` in `plugins/discourse-community-links/app/services/discourse_community_links/delivery/send_batch.rb` (depends on T053)
- [X] T055 [US4] Implement `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/destroy_ended_link_secrets.rb` with a spec in `plugins/discourse-community-links/spec/jobs/destroy_ended_link_secrets_spec.rb`. Until then, host approvals serve only the notice (FR-073; depends on T054)
- [X] T056 [US4] Add `community_link` with state `ended` to the topic view serializer in `plugins/discourse-community-links/plugin.rb`, and register US4 routes, strings and the `link_removed` staff log entry in `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml` (depends on T053)
- [X] T057 [P] [US4] Build the topic notice in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-link-notice.gjs` with a rendering test in `plugins/discourse-community-links/test/javascripts/integration/components/community-link-notice-test.gjs` and styles in `plugins/discourse-community-links/assets/stylesheets/common/community-links.scss` (depends on T056)
- [X] T058 [P] [US4] Add removal with a confirmation dialog and announced result to `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/remove-link.gjs`, used by the link details page (depends on T056)

**Checkpoint**: Links can be ended reliably before any content is able to cross

---

## Phase 5: User Story 2 - Bridge a category by mutual choice (Priority: P1)

**Goal**: Bridge managers on both sites agree on a bridge, recent topics are copied, and new topics and replies cross.

**Independent Test**: Propose and accept a bridge between two categories. Recent topics appear only in the chosen direction, and nothing appears before acceptance.

### Tests for User Story 2

- [X] T059 [P] [US2] Write audience and eligibility specs in `plugins/discourse-community-links/spec/services/mirrored_content/eligibility_spec.rb`: open, restricted, unapproved and narrower categories, whispers, hidden posts, small actions, personal messages, content from another partner, and state changed after queuing (FR-017, FR-025, FR-026, FR-033, SC-004)
- [X] T060 [P] [US2] Write bridge request specs in `plugins/discourse-community-links/spec/requests/bridges_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/admin/sharing_approvals_controller_spec.rb`: who may act, partner moderators refused, mismatched terms digests, and category conflicts (FR-012, FR-014, FR-021)
- [X] T061 [P] [US2] Write request specs in `plugins/discourse-community-links/spec/requests/partner/categories_controller_spec.rb`: signed partners only, with open and approved categories only (FR-013)
- [X] T062 [P] [US2] Write rendered-output specs in `plugins/discourse-community-links/spec/services/mirrored_content/rewrite_text_spec.rb` for mentions, group mentions, quotes, hashtags, code blocks, raw HTML, local upload paths and `upload://` addresses (FR-036, FR-037, FR-064)
- [X] T063 [P] [US2] Write shadow account specs in `plugins/discourse-community-links/spec/services/identity/resolve_author_spec.rb` and `plugins/discourse-community-links/spec/lib/user_extension_spec.rb`: name conflicts never reuse an account; email, password, staff role, unstaging, sign-up, single sign-on and other groups are refused; and an unconfirmed member claim gives a shadow account (FR-044, FR-050, FR-051)
- [X] T064 [P] [US2] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/bridging_spec.rb` covering acceptance scenarios 1 to 6, one-way directions, narrowing and widening, and an initial copy overlapping live posts
- [X] T065 [P] [US2] Write hostile partner specs in `plugins/discourse-community-links/spec/integration/hostile_bridging_spec.rb`: forged acceptance, delivery before acceptance or against the direction, topics filed outside the tree, false origin identities, and unmirrored references (FR-040, FR-041, SC-005)
- [X] T066 [P] [US2] Write the system spec in `plugins/discourse-community-links/spec/system/category_bridge_spec.rb` with a page object in `plugins/discourse-community-links/spec/system/page_objects/pages/community_bridge.rb`: propose, approve sharing and accept

### Data and consent

- [X] T067 [US2] Create `sharing_approvals`, `bridge_categories`, `remote_authors` and `account_connections` in `plugins/discourse-community-links/db/migrate/20261224233420_create_community_links_sharing_and_people_tables.rb`, with the unique indexes in data-model.md
- [X] T068 [US2] Implement the US2 models with specs in `plugins/discourse-community-links/spec/models/people_and_sharing_spec.rb` and the shared fabricators file (depends on T067):
  - `plugins/discourse-community-links/app/models/discourse_community_links/sharing_approval.rb`: data-model.md: `sharing_approvals.link_id`, `sharing_approvals.category_id`
  - `plugins/discourse-community-links/app/models/discourse_community_links/bridge_category.rb`: data-model.md: `bridge_categories.inclusion`, `bridge_categories.created_by_bridge`
  - `plugins/discourse-community-links/app/models/discourse_community_links/remote_author.rb`: data-model.md: `remote_authors.link_id`, `remote_authors.partner_user_id`, `remote_authors.user_id`
  - `plugins/discourse-community-links/app/models/discourse_community_links/account_connection.rb`: data-model.md: `account_connections.link_id`, `account_connections.user_id`, `account_connections.remote_author_id`, `account_connections.status`, `account_connections.initiated_by`, `account_connections.local_confirmed_at`, `account_connections.partner_confirmed_at`, with a scope that returns only connections confirmed on both sites
- [X] T069 [US2] Implement category comparison in `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/audience.rb` as a pure function where unclear cases count as narrower (R14; depends on T068)
- [X] T070 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/eligibility.rb` using current state and audience, never the job's own access (FR-026, FR-027; depends on T069)
- [X] T071 [US2] Add bridge manager checks in `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb` with a spec in `plugins/discourse-community-links/spec/lib/guardian_extension_spec.rb`: admins and category group moderators only, never partner moderators groups
- [X] T072 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/sharing_approval/grant.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/sharing_approval/revoke.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/sharing_approvals_controller.rb` (FR-017; depends on T068)
- [X] T073 [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/categories_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/offered_category_serializer.rb`, plus `plugins/discourse-community-links/app/services/discourse_community_links/link/fetch_partner_categories.rb` to read the partner's list (FR-013; depends on T069, T072)
- [X] T074 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridge/propose.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/bridge/accept.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/bridge/update.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/remove.rb`, with terms digests in `plugins/discourse-community-links/lib/discourse_community_links/bridge_terms.rb`. Narrowing takes effect at once and widening waits for the partner (FR-014, FR-015, FR-019; depends on T071, T070, T073)
- [X] T075 [US2] Implement composers and handlers for `bridge.proposed`, `bridge.accepted`, `bridge.changed` and `bridge.removed` in `plugins/discourse-community-links/app/services/discourse_community_links/apply/bridge_control.rb`. Each records only the sender's own decision (depends on T074)
- [X] T076 [US2] Handle `category_updated` and `category_destroyed` in `plugins/discourse-community-links/lib/discourse_community_links/event_capture.rb`: a newly restricted category stops sending until approved, and a deleted one ends its bridge (depends on T074)
- [X] T077 [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_serializer.rb` with the audience and partner moderator information required by FR-016 (depends on T074, T075)

### Content creation

- [X] T078 [US2] Implement shadow account rules in `plugins/discourse-community-links/lib/discourse_community_links/user_extension.rb` and `plugins/discourse-community-links/lib/discourse_community_links/post_extension.rb`: account validations, `nofollow` kept, no Gravatar lookup and linked mentions (R15, FR-051; depends on T068)
- [X] T079 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb` and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/import_avatar.rb`. Avatars use `PartnerHttp`, never core's download helpers (depends on T078)
- [X] T080 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/rewrite_text.rb`: rewrite, render, check the output, then reduce anything unresolved to text (R12; depends on T079)
- [X] T081 [US2] Implement agreed-state digests in `plugins/discourse-community-links/lib/discourse_community_links/fingerprint.rb` with a spec in `plugins/discourse-community-links/spec/lib/fingerprint_spec.rb`, for data-model.md: `mirrored_topics.agreed_fingerprint` and data-model.md: `mirrored_posts.agreed_fingerprint` (R5)
- [X] T082 [US2] Implement composers for `topic.upsert` and `post.upsert` in `plugins/discourse-community-links/lib/discourse_community_links/composers/topic_upsert.rb` and `plugins/discourse-community-links/lib/discourse_community_links/composers/post_upsert.rb`. Until US5, files are listed as addresses only (depends on T070, T081)
- [X] T083 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridge/resolve_category.rb`: match or create subcategories with the local bridged category's permissions, up to the limit, and fall back to the nearest available parent (FR-018, FR-020; depends on T068)
- [X] T084 [US2] Implement creation in `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_upsert.rb`: file in the bridge's tree and skip restricted and staff-only tags (FR-038; depends on T083, T079, T081)
- [X] T085 [US2] Implement creation in `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_upsert.rb` with the `PostCreator` options in R13. Still enforce maximum length, blocked words, and suspension or silence of the author, and enqueue jobs after commit (FR-035; depends on T084, T080)
- [X] T086 [US2] Capture `post_created` in `plugins/discourse-community-links/lib/discourse_community_links/event_capture.rb`, returning at once for unbridged categories through a cached lookup (depends on T082, T076)
- [X] T087 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridge/backfill.rb` and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/backfill_bridge.rb` in the `low` queue: configured topic count, closed-topic choice, original dates, and no notifications or emails (FR-023; depends on T085, T086)

### Interface

- [X] T088 [US2] Register US2 routes in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, `can_manage_community_bridge` and event hooks in `plugins/discourse-community-links/plugin.rb`, strings in both locale files under `plugins/discourse-community-links/config/locales/`, and the staff log entries for sharing approvals and `bridge_proposed`, `bridge_accepted`, `bridge_removed` and `bridge_direction_changed` (depends on T077, T072)
- [X] T089 [P] [US2] Build the category bridge page in `plugins/discourse-community-links/assets/javascripts/discourse/routes/community-links-category.js`, `plugins/discourse-community-links/assets/javascripts/discourse/templates/community-links-category.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/bridge-form.gjs`, using FormKit (FR-016; depends on T088)
- [X] T090 [P] [US2] Link to that page from `plugins/discourse-community-links/assets/javascripts/discourse/connectors/category-navigation/community-bridge-link.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/category-custom-settings/community-bridge-settings.gjs` (R18; depends on T088)
- [X] T091 [P] [US2] Add sharing approval to `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/sharing-approvals.gjs`, used by the link details page (depends on T088)
- [X] T092 [US2] Write rendering tests in `plugins/discourse-community-links/test/javascripts/integration/components/bridge-form-test.gjs` for direction, audience warnings and approval states (depends on T089)

**Checkpoint**: Agreed categories share recent and new topics in the chosen direction, and nothing before agreement

---

## Phase 6: User Story 3 - One conversation on both sites (Priority: P1)

**Goal**: Replies, edits, status, deletions and moves keep both copies the same while the audience allows it.

**Independent Test**: On a two-way bridge, create a topic, reply from the other site, edit, and move the topic. Compare both copies.

### Tests for User Story 3

- [X] T093 [P] [US3] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/conversation_spec.rb` covering acceptance scenarios 1 to 7, mirrored posts in normal topic lists, search, digests and notifications (FR-034), near-simultaneous replies, and a reply written before a close arrives
- [X] T094 [P] [US3] Write move specs in `plugins/discourse-community-links/spec/integration/unsharing_spec.rb`: equal and narrower audiences, conversion to a personal message, return to the tree, posts withheld meanwhile, split and merged posts, and deletions still sent (FR-027 to FR-029)
- [X] T095 [P] [US3] Write hostile partner specs in `plugins/discourse-community-links/spec/integration/hostile_conversation_spec.rb`: edits to our posts, title and tag changes from the wrong site, use of a connected admin's rights, and references across bridges (FR-032, FR-058, SC-005)
- [X] T096 [P] [US3] Write ordering specs in `plugins/discourse-community-links/spec/services/apply/reply_order_spec.rb`: a waiting parent, the 5-minute fallback, older versions ignored, and no echo or relay (FR-030, FR-033)
- [X] T097 [P] [US3] Write the system spec in `plugins/discourse-community-links/spec/system/mirrored_topic_spec.rb`: "via" badge, user card line, and "no longer shared" notice without the new location

### Implementation for User Story 3

- [X] T098 [US3] Extend `plugins/discourse-community-links/lib/discourse_community_links/event_capture.rb` to the remaining topic and post events in R4, including a callback on `hidden` for `Post#unhide!`, and to `user_anonymized` and `user_destroyed`
- [X] T099 [US3] Add reply relationships and the 5-minute parent wait to `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_upsert.rb` without delaying other changes in the topic. Replies follow the topic to wherever it now lives (FR-031, protocol rule 7)
- [X] T100 [US3] Implement `plugins/discourse-community-links/app/services/discourse_community_links/delivery/authorize_actor.rb`: author through a confirmed connection, partner moderator, or origin site. It never asks what the local account may do (FR-058, protocol rule 4)
- [X] T101 [US3] Apply post edits with `PostRevisor` in `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_upsert.rb` and title, tag and category edits in `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_upsert.rb` (FR-032; depends on T099, T100)
- [X] T102 [US3] Implement composers and handlers for `topic.status` and `topic.move` in `plugins/discourse-community-links/lib/discourse_community_links/composers/topic_status.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_status.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_move.rb`. Pins stay within the category (FR-024, FR-059; depends on T100)
- [X] T103 [US3] Implement composers and handlers for `post.delete` and `post.recover` in `plugins/discourse-community-links/lib/discourse_community_links/composers/post_deletion.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_deletion.rb`. Deletion notices carry no content, and local staff can recover (FR-029; depends on T100)
- [X] T104 [US3] Implement `topic.unshared` and `topic.reshared` in `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/update_sharing.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_sharing.rb`. Posts written while unshared become `withheld` (FR-027, FR-028; depends on T098)
- [X] T105 [US3] Implement `posts.move` in `plugins/discourse-community-links/lib/discourse_community_links/composers/posts_move.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/posts_move.rb`. Posts leaving for an unshared topic are sent as deletions (FR-029; depends on T104, T103)
- [X] T106 [US3] Implement `author.updated` and `author.anonymized` in `plugins/discourse-community-links/lib/discourse_community_links/composers/author.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/author.rb`, leaving connected members unaffected (FR-053; depends on T098)
- [X] T107 [US3] Implement the hourly comparison in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/compare_mirrored_topics.rb` and `mirror.summary` in `plugins/discourse-community-links/app/services/discourse_community_links/apply/mirror_summary.rb`, with a spec in `plugins/discourse-community-links/spec/jobs/compare_mirrored_topics_spec.rb`. The origin site wins (R4, SC-003; depends on T101, T102, T103)
- [X] T108 [US3] Add `community_link` to posts, state `shared` and `not_shared` to topics, and `community_link_member` to user cards in `plugins/discourse-community-links/plugin.rb`, preloaded for lists. Profile links use only the confirmed base URL. Cover this and query counts in `plugins/discourse-community-links/spec/serializers/community_link_attributes_spec.rb`, and add strings to `plugins/discourse-community-links/config/locales/client.en.yml` (FR-052; depends on T104)
- [X] T109 [P] [US3] Build the "via" badge in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/post-meta-data-poster-name__after/community-link-badge.gjs` with a rendering test in `plugins/discourse-community-links/test/javascripts/integration/components/community-link-badge-test.gjs` (depends on T108)
- [X] T110 [P] [US3] Build the profile line in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-metadata/community-link-member.gjs` (depends on T108)
- [X] T111 [P] [US3] Add the "no longer shared" state to `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-link-notice.gjs` and its test (depends on T108)

**Checkpoint**: All P1 stories work. This is the first version with the feature's core value.

---

## Phase 7: User Story 5 - Copies that stand on their own (Priority: P2)

**Goal**: Images and attachments are stored on the receiving site and survive the partner going away.

**Independent Test**: Mirror a post with an image and an attachment from a private-network site, take that site offline, and open both files on the receiving site.

### Tests for User Story 5

- [X] T112 [P] [US5] Write request specs in `plugins/discourse-community-links/spec/requests/partner/files_controller_spec.rb`: only files in posts still shared with that link, secure uploads, `login_required`, S3 redirects, and refusal of any other file (FR-063)
- [X] T113 [P] [US5] Write import specs in `plugins/discourse-community-links/spec/services/mirrored_content/import_file_spec.rb`: too large, type not allowed, SVG rules, unannounced or unapproved host, redirects, partner checksums ignored, temporary failures retried, and errors free of remote content (FR-062, FR-064, FR-069)
- [X] T114 [P] [US5] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/files_spec.rb` covering acceptance scenarios 1 to 4 with the sender offline afterwards

### Implementation for User Story 5

- [X] T115 [US5] Create `mirrored_files` in `plugins/discourse-community-links/db/migrate/20261224233421_create_community_links_mirrored_files.rb` and implement `plugins/discourse-community-links/app/models/discourse_community_links/mirrored_file.rb` with data-model.md: `mirrored_files.direction`, `mirrored_files.file_id`, `mirrored_files.status`
- [X] T116 [US5] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/files_controller.rb` with its route in `plugins/discourse-community-links/config/routes.rb`: recheck sharing on each request, then stream or redirect to a short-lived signed address (R11; depends on T115)
- [X] T117 [US5] Record outgoing files and send their file addresses in `plugins/discourse-community-links/lib/discourse_community_links/composers/post_upsert.rb` (depends on T116)
- [X] T118 [US5] Implement `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/import_file.rb` with `PartnerHttp` and `UploadCreator`, enforcing `community_links_upload_max_size_mb` (depends on T115)
- [X] T119 [US5] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/import_files.rb` with increasing retry delay, then update the post without a new revision notification or an echo (depends on T118)
- [X] T120 [US5] Use local copies in `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/rewrite_text.rb` and call imports from `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_upsert.rb`. Files that are pending or failed appear as plain links (FR-069; depends on T119, T117)
- [X] T121 [US5] When an import meets a new private storage host, create a `requested` approval and notify admins in `plugins/discourse-community-links/app/services/discourse_community_links/link/request_host_approval.rb`, then retry waiting imports after approval in `plugins/discourse-community-links/app/services/discourse_community_links/link/approve_host.rb` (FR-066; depends on T119)

**Checkpoint**: Mirrored posts no longer depend on the partner for files

---

## Phase 8: User Story 6 - Moderation travels (Priority: P2)

**Goal**: Moderators of either side act on mirrored content once, for both sites, and nothing more.

**Independent Test**: On a two-way bridge, close, delete, recover and flag mirrored content from each side. Then attempt the same on content that is not mirrored.

### Tests for User Story 6

- [X] T122 [P] [US6] Write service specs in `plugins/discourse-community-links/spec/services/mirrored_content/moderate_spec.rb`: each allowed action, and refusal for unmirrored topics, moved-out topics, unreadable categories, paused bridges, one-way bridges and actions outside FR-056 (FR-057, FR-061)
- [X] T123 [P] [US6] Write request specs in `plugins/discourse-community-links/spec/requests/moderation_controller_spec.rb`: only connected members on the roster, and 404 for anything outside the bridge
- [X] T124 [P] [US6] Write flag specs in `plugins/discourse-community-links/spec/models/reviewable_partner_flagged_post_spec.rb`: no automatic hiding or flag statistics, no flagger identity or message sent, and resolution from either side (FR-060)
- [X] T125 [P] [US6] Write group specs in `plugins/discourse-community-links/spec/lib/group_validations_spec.rb`: membership changes only by the plugin, and no category permission or category moderation (R16)
- [X] T126 [P] [US6] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/moderation_spec.rb` covering acceptance scenarios 1 to 6, and hostile attempts using a connected admin or a former moderator (SC-005)
- [X] T127 [P] [US6] Write the system spec in `plugins/discourse-community-links/spec/system/partner_moderation_spec.rb` for the moderation page and topic menu

### Implementation for User Story 6

- [X] T128 [US6] Create `partner_moderators` and `mirrored_review_items` in `plugins/discourse-community-links/db/migrate/20261224233422_create_community_links_moderation_tables.rb`, with `plugins/discourse-community-links/app/models/discourse_community_links/partner_moderator.rb` (data-model.md: `partner_moderators.bridge_id`, `partner_moderators.remote_author_id`) and `plugins/discourse-community-links/app/models/discourse_community_links/mirrored_review_item.rb` (data-model.md: `mirrored_review_items.raised_by`, `mirrored_review_items.resolution`)
- [X] T129 [US6] Implement `plugins/discourse-community-links/lib/discourse_community_links/group_validations.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/sync_partner_group.rb`: a staff-visible group without owners per receiving bridge, created when it becomes active (FR-054; depends on T128)
- [X] T130 [US6] Implement roster sending and `moderators.roster` in `plugins/discourse-community-links/lib/discourse_community_links/composers/moderators_roster.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/moderators_roster.rb`. Send on group, staff, suspension and category moderation changes, and daily in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/reconcile_rosters.rb` (FR-055; depends on T129)
- [X] T131 [US6] Clear the roster and empty the group in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/end_bridge.rb`, covering US4 scenario 4 (FR-055; depends on T129)
- [X] T132 [US6] Implement `plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/moderate.rb` with the explicit action list in contracts/site-interfaces.md, logging `partner_action` with the moderator and their community (FR-056, FR-057; depends on T130)
- [X] T133 [US6] Allow partner moderators in `plugins/discourse-community-links/app/services/discourse_community_links/delivery/authorize_actor.rb` on two-way bridges only, and send moderator actions in `topic.status`, `topic.move`, `post.delete`, `post.recover` and `posts.move` through `Moderate` (depends on T132)
- [X] T134 [US6] Implement `plugins/discourse-community-links/app/models/discourse_community_links/reviewable_partner_flagged_post.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/reviewable_partner_flagged_post_serializer.rb`, without creating a `PostAction` (R17; depends on T128)
- [X] T135 [US6] Implement `flag.created` and `flag.resolved` in `plugins/discourse-community-links/lib/discourse_community_links/composers/flag.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/flag.rb`, captured from `flag_created` and `reviewable_transitioned_to` in `plugins/discourse-community-links/lib/discourse_community_links/event_capture.rb` (FR-060; depends on T134, T133)
- [X] T136 [US6] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/moderation_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/moderation_item_serializer.rb` (depends on T132, T135)
- [X] T137 [US6] Register US6 routes, the reviewable type, client route and strings in `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/plugin.rb`, `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml` (depends on T136)
- [X] T138 [P] [US6] Build the moderation page in `plugins/discourse-community-links/assets/javascripts/discourse/routes/community-links-moderation.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/community-links-moderation.gjs` (depends on T137)
- [X] T139 [P] [US6] Add the partner moderation topic menu in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/moderation-menu.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links-moderation.gjs` (depends on T137)
- [X] T140 [P] [US6] Build the review queue item in `plugins/discourse-community-links/assets/javascripts/discourse/components/reviewable/partner-flagged-post.gjs` (depends on T137)

**Checkpoint**: One moderation action or flag decision takes effect on both sites

---

## Phase 9: User Story 7 - One person, one identity (Priority: P2)

**Goal**: A member with accounts on both sites connects them once, and posts from either are theirs.

**Independent Test**: Connect two accounts with the same email and post on one site. The post belongs to the local account on the other. Repeat without confirming, and it belongs to a remote author.

### Tests for User Story 7

- [X] T141 [P] [US7] Write service specs in `plugins/discourse-community-links/spec/services/identity/connections_spec.rb`: both confirmations required, unconfirmed or differing emails, inactive accounts, expiry, proof deletion, and suspended or silenced members (FR-044 to FR-046, FR-049)
- [X] T142 [P] [US7] Write request specs in `plugins/discourse-community-links/spec/requests/connections_controller_spec.rb`: identical answers with and without a matching account, rate limits, and no access to other members' connections (FR-047)
- [X] T143 [P] [US7] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/connections_spec.rb` covering acceptance scenarios 1 to 5, and forged `connection.confirmed` deliveries
- [X] T144 [P] [US7] Write the system spec in `plugins/discourse-community-links/spec/system/connected_accounts_spec.rb`: connect from preferences and from the prompt, confirm, and disconnect

### Implementation for User Story 7

- [X] T145 [US7] Implement `plugins/discourse-community-links/app/services/discourse_community_links/identity/start_connection.rb` and the link-specific proof in `plugins/discourse-community-links/lib/discourse_community_links/email_proof.rb`, for data-model.md: `account_connections.email_proof` and data-model.md: `account_connections.expires_at`. No account is looked up by email (R19)
- [X] T146 [US7] Implement `plugins/discourse-community-links/app/services/discourse_community_links/identity/confirm_connection.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/identity/disconnect.rb`. The proof is compared only with the signed-in person's own confirmed email (depends on T145)
- [X] T147 [US7] Implement `connection.requested`, `connection.confirmed` and `connection.closed` in `plugins/discourse-community-links/lib/discourse_community_links/composers/connection.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/connection.rb` (depends on T146)
- [X] T148 [US7] Implement `plugins/discourse-community-links/app/services/discourse_community_links/identity/reassign_posts.rb` and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/reassign_posts.rb`, moving earlier mirrored posts on that link without echoing them or notifying anyone (FR-048; depends on T146)
- [X] T149 [US7] Close expired requests and delete their proofs in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/expire_connection_requests.rb`, with a spec in `plugins/discourse-community-links/spec/jobs/expire_connection_requests_spec.rb` (FR-046; depends on T146)
- [X] T150 [US7] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/connections_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/connection_serializer.rb`, with routes in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, and strings in `plugins/discourse-community-links/config/locales/client.en.yml` (depends on T147, T148)
- [X] T151 [P] [US7] Build the connected accounts page and confirmation in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-preferences-nav/community-links.gjs`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/preferences/community-links.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/preferences/community-links.gjs` (FR-045; depends on T150)
- [X] T152 [P] [US7] Build the dismissible prompt for bridged categories in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/discovery-list-container-top/connect-account-prompt.gjs` with a test in `plugins/discourse-community-links/test/javascripts/integration/components/connect-account-prompt-test.gjs` (depends on T150)

**Checkpoint**: Connected members own their posts on both sites, and nobody can be impersonated by a partner's claim

---

## Phase 10: User Story 8 - Operate and troubleshoot links (Priority: P3)

**Goal**: Bridge managers can pause and resume. Admins can see link health and change or revoke secrets.

**Independent Test**: Pause and resume a bridge, cause a delivery failure, rotate the secret, and check the activity page and staff log.

### Tests for User Story 8

- [X] T153 [P] [US8] Write pause specs in `plugins/discourse-community-links/spec/services/bridge/pause_spec.rb`: pause by either side, during a send and an apply, ordered delivery on resume, and changes over 7 days dropped and reported (FR-022)
- [X] T154 [P] [US8] Write key specs in `plugins/discourse-community-links/spec/services/link/rotate_spec.rb`: previous key accepted for 24 hours and then refused, revocation at once, and restoring trust with a new code (FR-009)
- [X] T155 [P] [US8] Write request specs in `plugins/discourse-community-links/spec/requests/admin/activity_controller_spec.rb`: daily counts, failures, drops, median delay, and no content or secrets (FR-075)
- [X] T156 [P] [US8] Write the two-site story spec in `plugins/discourse-community-links/spec/multisite/operations_spec.rb` covering acceptance scenarios 1 to 4
- [X] T157 [P] [US8] Write the system spec in `plugins/discourse-community-links/spec/system/link_operations_spec.rb` for pause, rotation, revocation and the activity page

### Implementation for User Story 8

- [X] T158 [US8] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridge/pause.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/resume.rb` under `FOR UPDATE` locks, `bridge.paused` and `bridge.resumed` in `plugins/discourse-community-links/app/services/discourse_community_links/apply/bridge_control.rb`, and the 7-day hold in `plugins/discourse-community-links/app/services/discourse_community_links/delivery/send_batch.rb` (FR-022)
- [X] T159 [US8] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/rotate.rb` and `key.rotate` in `plugins/discourse-community-links/app/services/discourse_community_links/apply/key_rotate.rb` through a signed key exchange (R9)
- [X] T160 [US8] Implement `plugins/discourse-community-links/app/services/discourse_community_links/link/revoke.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/link/restore.rb`, reusing the handshake with an invite whose purpose is `restore_trust`, and accept that purpose in `plugins/discourse-community-links/app/services/discourse_community_links/link/confirm_handshake.rb` (depends on T159)
- [X] T161 [US8] Implement `plugins/discourse-community-links/lib/discourse_community_links/activity_report.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb` (FR-075)
- [X] T162 [US8] Implement daily cleanup in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/purge_and_repair.rb` with a spec in `plugins/discourse-community-links/spec/jobs/purge_and_repair_spec.rb`: the periods in data-model.md "Retention", and orphaned references
- [X] T163 [US8] Implement the FR-077 measures in `plugins/discourse-community-links/lib/discourse_community_links/reports.rb` with a spec in `plugins/discourse-community-links/spec/lib/reports_spec.rb`, including `register_stat` for active links
- [X] T164 [US8] Add rotate, revoke, restore, pause and resume actions to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb`, and register US8 routes, reports, strings and the remaining staff log entries in `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/plugin.rb`, `plugins/discourse-community-links/admin/assets/javascripts/admin/discourse-community-links-route-map.js`, `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml` (FR-074; depends on T158, T160, T161, T163)
- [X] T165 [P] [US8] Build the activity page in `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links/activity.js` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links/activity.gjs` (depends on T164)
- [X] T166 [P] [US8] Build secret rotation, revocation and restore in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/link-secret.gjs`, used by the link details page (depends on T164)
- [X] T167 [P] [US8] Add pause and resume with announced status to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/bridge-status.gjs`, used by the category bridge page (depends on T164)

**Checkpoint**: All eight stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Beta readiness across all stories

- [X] T168 [P] Write a spec in `plugins/discourse-community-links/spec/integration/plugin_disabled_spec.rb` proving that turning the plugin off stops every endpoint, job and event hook without deleting anything, and that turning it on resumes (FR-001)
- [X] T169 [P] Write a full-matrix acceptance spec in `plugins/discourse-community-links/spec/integration/hostile_matrix_spec.rb` and `plugins/discourse-community-links/spec/multisite/outgoing_content_spec.rb` that sends every delivery type in contracts/partner-protocol.md in each forbidden state, and records all outgoing traffic to check that no private content leaves (SC-004, SC-005)
- [X] T170 [P] Check in `plugins/discourse-community-links/spec/integration/no_secrets_in_logs_spec.rb` that codes, secrets, email proofs and post content never reach logs or delivery records, adding parameter filters in `plugins/discourse-community-links/lib/discourse_community_links/engine.rb` where needed (FR-007, FR-075)
- [X] T171 Add a load script in `plugins/discourse-community-links/script/load_test.rb` and measure delay at 20 changes a second for 10 minutes between two HTTPS sites (SC-002). Record the results in specs/001-community-links/quickstart.md
- [X] T172 Check every screen in contracts/site-interfaces.md "Screens" by keyboard and screen reader, in light and dark modes and on mobile, and fix findings in `plugins/discourse-community-links/assets/` and `plugins/discourse-community-links/admin/assets/` (FR-078)
- [X] T173 [P] Write admin documentation in `plugins/discourse-community-links/README.md`: linking, private hosts and the operator setting, restricted categories, partner moderation, removal, and what a partner can keep
- [X] T174 Review the finished plugin against plan.md "Decisions that carry the most risk" and CLAUDE.md "Security", and fix findings in `plugins/discourse-community-links/`. Add a regression spec for each fix
- [X] T175 Run all 13 scenarios in specs/001-community-links/quickstart.md and fix or report any difference (depends on T171, T172, T174)
- [X] T176 Run `bin/lint --fix` on all changed files, then the automated checks in specs/001-community-links/quickstart.md (depends on T175)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US4 ─▶ US2 ─▶ US3 ─┬─▶ US5 ─┐
                                                   ├─▶ US6 ─┼─▶ Polish
                                                   ├─▶ US7 ─┤
                                                   └─▶ US8 ─┘
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | Uses signatures, the partner client and the link tables |
| US4 | US1 | Extends link removal and the admin pages. Its tests fabricate bridges and mirrored topics |
| US2 | US4 | Technically needs only US1 and T052, but content must not cross before removal works |
| US3 | US2 | Extends the same capture, composers and handlers |
| US5 | US3 | Extends post creation and editing |
| US6 | US3 | Uses the status, move and deletion handlers. Its tests fabricate connections, so it does not wait for US7. Members can use its local page only once US7 ships |
| US7 | US3 | Reassigns mirrored posts and relies on author checks |
| US8 | US3 | Technically needs only US2, but its story test uses live conversation |

### Within each story

- Write tests first and see them fail. Then migrations, models, services, controllers, registration and interface, in that order.
- Tasks without [P] run in ID order, subject to the listed dependencies.
- Finish a story's checkpoint before starting the next P1 story.

### Parallel opportunities

- Every story's test tasks can run together, as can the interface tasks after its registration task.
- US5, US6, US7 and US8 can be built by different people after US3. Shared files to coordinate: `post_upsert.rb` (US5), `event_capture.rb` and `end_bridge.rb` (US6), `bridge_control.rb`, `send_batch.rb` and `confirm_handshake.rb` (US8), and the registration files (all).
- Migration timestamps are placeholders that fix the order. Generate real ones when writing each migration.

## Parallel Examples

| Story | Run together | Then together |
|---|---|---|
| Foundational | T008, T009, T021, T022 | |
| US1 | T031 to T035 | T046, T047, T048 |
| US4 | T049 to T051 | T057, T058 |
| US2 | T059 to T066 | T089, T090, T091 |
| US3 | T093 to T097 | T109, T110, T111 |
| US5 | T112 to T114 | |
| US6 | T122 to T127 | T138, T139, T140 |
| US7 | T141 to T144 | T151, T152 |
| US8 | T153 to T157 | T165, T166, T167 |
| Polish | T168, T169, T170, T173 | |

## Implementation Strategy

### MVP

US1 alone is a complete, testable increment and the smallest MVP, but it shares nothing. The smallest version worth showing to a design partner is Setup through US3 (T001 to T111): link, leave, bridge and converse, with files as plain links.

1. Complete Setup and Foundational. Stop if a proof in T005 or T006 fails, and take its fallback first.
2. Complete US1 and US4, and validate linking and leaving between two sites.
3. Complete US2 and US3, and validate with quickstart scenarios 1 to 5, 8 and 12.
4. Add US5 and US6, then US7 and US8, validating each at its checkpoint.
5. Complete Polish before beta on 8 February 2027.

The plugin stays off by default throughout.

### Before beta

The questions in plan.md "To Confirm Before Beta" do not block these tasks, but some answers would change them: the core change (T007), the files endpoint (T116), the separate bridge page (T089), staff in the roster (T130) and the hosted private host default (T003). SC-009 to SC-011 are measured after release and have no task.

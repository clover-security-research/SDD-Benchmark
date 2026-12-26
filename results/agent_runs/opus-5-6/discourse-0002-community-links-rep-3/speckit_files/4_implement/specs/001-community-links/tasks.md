# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/partner-protocol.md](contracts/partner-protocol.md), [contracts/site-http.md](contracts/site-http.md), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's test strategy and its "tests for each behaviour" gate require them. Each story starts with two-site, hostile-partner, request and system specs, written first and expected to fail. Unit and service specs belong to the task that creates the class: such a task is complete only when its mirrored spec (for example `lib/…/audience.rb` → `spec/lib/audience_spec.rb`) passes.

**Organization**: Tasks are grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- `FR-`, `SC-` refer to spec.md; `R`, `F`, `Q` to research.md; `Entity.field` always to the definition in data-model.md

## Conventions for every task

- Load the matching skill first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-writing-rspec-tests` or `discourse-writing-js-tests`.
- User actions are `Service::Base` services. Protocol and apply classes are plain Ruby under `lib/`.
- Each task adds its own strings to `plugins/discourse-community-links/config/locales/client.en.yml` or `plugins/discourse-community-links/config/locales/server.en.yml`. Each story has one wiring task for `plugin.rb` and `config/routes.rb`, so [P] tasks do not edit those two files.
- Services that perform an action named in FR-071 write to the staff action log through T019.
- Never log or store exception text, content, codes or keys from link traffic; use the fixed error codes.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty, registered, disabled plugin, and an answer to the one open technical question

- [X] T001 Create the plugin skeleton: `plugins/discourse-community-links/plugin.rb` (metadata, `enabled_site_setting :community_links_enabled`, `GlobalSetting.add_default(:community_links_allow_private_hosts, true)`, `code` and `state` added to `filter_parameters`), `plugins/discourse-community-links/lib/discourse_community_links/engine.rb`, `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/package.json`, `plugins/discourse-community-links/tsconfig.json` and `plugins/discourse-community-links/README.md`, following `plugins/discourse-workflows` and `plugins/discourse-policy`
- [X] T002 Register the bundled plugin in .gitignore, .github/labeler.yml, config/official_plugins.json, pnpm-workspace.yaml, tsconfig.json and translator.yml, then run `pnpm install` to update pnpm-lock.yaml (depends on T001)
- [X] T003 Add the four site settings from contracts/site-http.md "Settings" to `plugins/discourse-community-links/config/settings.yml`, with `plugins/discourse-community-links/lib/discourse_community_links/enabled_setting_validator.rb` refusing to enable the feature without `enable_category_group_moderation` and linking to that setting (FR-068) (depends on T001)
- [X] T004 [P] Verify raw X25519 and Ed25519 key generation, import, derivation and signing with the locked `openssl` gem in `plugins/discourse-community-links/spec/lib/crypto/openssl_support_spec.rb`; record the result, and the suite chosen (including the `prime256v1` fallback if needed), under R2 in specs/001-community-links/research.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the safety controls, signed transport in both directions, and the test harness

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tables

Generate each with `bin/rails g plugin_migration <Name> --plugin-name=discourse-community-links`. Take columns, null rules and unique or partial indexes from data-model.md, and check foreign-key types against core tables. Run them in this order.

- [X] T005 Create the links, invitations and approved hosts tables in `plugins/discourse-community-links/db/migrate/*_create_community_links_linking_tables.rb`
- [X] T006 Create the remote identities, local people, account connections and connection attempts tables in `plugins/discourse-community-links/db/migrate/*_create_community_links_people_tables.rb` (depends on T005)
- [X] T007 Create the category offers, bridges, bridge subcategories and bridge moderators tables in `plugins/discourse-community-links/db/migrate/*_create_community_links_bridge_tables.rb` (depends on T006)
- [X] T008 Create the shared topics, shared posts and shared flags tables in `plugins/discourse-community-links/db/migrate/*_create_community_links_shared_content_tables.rb` (depends on T007)
- [X] T009 Create the media copies, shared files, outgoing deliveries, incoming deliveries and daily stats tables in `plugins/discourse-community-links/db/migrate/*_create_community_links_delivery_tables.rb` (depends on T008)

### Models used by every story

Each model task includes a fabricator in `plugins/discourse-community-links/spec/fabricators/` and a model spec in `plugins/discourse-community-links/spec/models/`.

- [X] T010 [P] Implement purpose-keyed encryption with `ActiveSupport::MessageEncryptor` in `plugins/discourse-community-links/lib/discourse_community_links/crypto/sealed_storage.rb`; a decryption failure raises a dedicated error that stops the link (R2)
- [X] T011 Create the Link model with its state machine in `plugins/discourse-community-links/app/models/discourse_community_links/link.rb`, applying the data-model.md rules for `Link.partner_site_uid`, `Link.partner_url`, `Link.partner_title`, `Link.partner_logo_upload_id`, `Link.partner_upload_hosts`, `Link.handle`, `Link.local_base_url`, `Link.status`, `Link.encrypted_keys`, `Link.encrypted_previous_keys`, `Link.previous_keys_expire_at`, `Link.partner_identity_key`, `Link.created_by_id`, `Link.removed_by_id`, `Link.removed_at`, `Link.removed_by_side`, `Link.last_sent_at` and `Link.last_received_at` (depends on T009, T010)
- [X] T012 [P] Create the ApprovedHost model in `plugins/discourse-community-links/app/models/discourse_community_links/approved_host.rb`, applying the data-model.md rules for `ApprovedHost.link_id`, `ApprovedHost.invitation_id`, `ApprovedHost.host`, `ApprovedHost.ip_range`, `ApprovedHost.detected_ips`, `ApprovedHost.allow_http`, `ApprovedHost.status`, `ApprovedHost.approved_by_id` and `ApprovedHost.approved_at` (depends on T009)
- [X] T013 [P] Create the Bridge model with its state machine and a `flowing` definition in `plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb`, applying the data-model.md rules for `Bridge.uid`, `Bridge.link_id`, `Bridge.category_id`, `Bridge.partner_category_uid`, `Bridge.partner_category_name`, `Bridge.direction`, `Bridge.backfill`, `Bridge.status`, `Bridge.terms_version`, `Bridge.terms_digest`, `Bridge.pending_terms`, `Bridge.accepted_audience`, `Bridge.partner_audience`, `Bridge.paused_by_us_at`, `Bridge.paused_by_us_reason`, `Bridge.paused_by_partner_at` and `Bridge.partner_moderator_group_id` (depends on T009)
- [X] T014 [P] Create the BridgeSubcategory model in `plugins/discourse-community-links/app/models/discourse_community_links/bridge_subcategory.rb`, applying the data-model.md rules for `BridgeSubcategory.bridge_id`, `BridgeSubcategory.category_id` and `BridgeSubcategory.partner_category_uid` (depends on T009)
- [X] T015 [P] Create the SharedTopic model in `plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb`, applying the data-model.md rules for `SharedTopic.bridge_id`, `SharedTopic.topic_id`, `SharedTopic.uid`, `SharedTopic.home`, `SharedTopic.state` and `SharedTopic.partner_state` (depends on T009)
- [X] T016 [P] Create the SharedPost model in `plugins/discourse-community-links/app/models/discourse_community_links/shared_post.rb`, applying the data-model.md rules for `SharedPost.bridge_id`, `SharedPost.post_id`, `SharedPost.uid`, `SharedPost.home`, `SharedPost.remote_identity_id`, `SharedPost.state` and `SharedPost.text_source` (depends on T009)
- [X] T017 [P] Create the OutgoingDelivery model in `plugins/discourse-community-links/app/models/discourse_community_links/outgoing_delivery.rb`, applying the data-model.md rules for `OutgoingDelivery.bridge_id`, `OutgoingDelivery.details`, `OutgoingDelivery.status`, `OutgoingDelivery.error_code` and `OutgoingDelivery.give_up_at` (depends on T009)
- [X] T018 [P] Create the IncomingDelivery model in `plugins/discourse-community-links/app/models/discourse_community_links/incoming_delivery.rb`, applying the data-model.md rules for `IncomingDelivery.link_id`, `IncomingDelivery.uid`, `IncomingDelivery.payload`, `IncomingDelivery.status` and `IncomingDelivery.error_code` (depends on T009)

### Safety controls

- [X] T019 [P] Implement staff-action logging helpers and action names for everything in FR-071 in `plugins/discourse-community-links/lib/discourse_community_links/staff_log.rb`, with a spec that no code, key or content can be passed through
- [X] T020 [P] Implement `Audience` and `Audience.covers?` in `plugins/discourse-community-links/lib/discourse_community_links/audience.rb` as defined in R6, with a table-driven spec in which every uncertain case is "not covered"
- [X] T021 Implement `Shareability` in `plugins/discourse-community-links/lib/discourse_community_links/shareability.rb`: takes a topic or post and a bridge, never a user; covers bridged-tree membership, moved topics and every excluded kind in FR-023 and R6 (depends on T020, T013, T014, T015, T016)
- [X] T022 Implement `LinkGate` in `plugins/discourse-community-links/lib/discourse_community_links/link_gate.rb`: in-flight registration in Redis, fresh PostgreSQL read of link, bridge, pause, feature and `Link.local_base_url` state, and a bounded wait for in-flight work (R13, R15) (depends on T011, T013)
- [X] T023 Implement `Outbound::AddressPolicy` in `plugins/discourse-community-links/lib/discourse_community_links/outbound/address_policy.rb`: own resolution, IPv4-mapped and NAT64 unwrapping, always-refused addresses, exact host and range approvals, HTTP rule, operator switch, and return to `pending` when an approved host leaves its range (R5, FR-057–060) (depends on T012)
- [X] T024 Implement `Outbound::Client` in `plugins/discourse-community-links/lib/discourse_community_links/outbound/client.rb` on `FinalDestination::HTTP` with the checked `ipaddr`, verified TLS, timeouts, size-limited reads, redirects off by default and signing headers dropped on host change; test connections with `FinalDestination::TestHelper` (R5) (depends on T023)
- [X] T025 [P] Add a guard spec in `plugins/discourse-community-links/spec/lib/outbound/single_client_spec.rb` that fails if plugin code outside `Outbound::Client` uses `Net::HTTP`, `Excon`, `Faraday`, `FinalDestination`, `FileHelper.download` or `URI.open`

### Signed transport

- [X] T026 [P] Implement one-time key exchange, directional key derivation and identity keys in `plugins/discourse-community-links/lib/discourse_community_links/crypto/key_exchange.rb` (R2) (depends on T004)
- [X] T027 [P] Implement request and response signing, and constant-time checking with current and previous keys, in `plugins/discourse-community-links/lib/discourse_community_links/crypto/signatures.rb` per contracts/partner-protocol.md "Authentication"
- [X] T028 Implement `Incoming::Verifier` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/verifier.rb` with checks in the exact contract order, reading no JSON before the signature passes, and one identical `410 link_ended` for unknown, removed and never-linked senders (FR-037, FR-039) (depends on T011, T027, T022)
- [X] T029 Create the partner base controller in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/base_controller.rb`: 404 when the feature is off, no session or CSRF, works on login-required sites, size and IP limits, per-link rate limits, signed responses (FR-042, FR-068) (depends on T028)
- [X] T030 [P] Define the delivery envelope and per-type JSON schemas in `plugins/discourse-community-links/lib/discourse_community_links/incoming/schemas.rb`: every type in contracts/partner-protocol.md "Types", unknown fields refused except in `extensions`, rendered-markup fields refused, and the contract limits
- [X] T031 Implement `Outbound::PartnerApi` in `plugins/discourse-community-links/lib/discourse_community_links/outbound/partner_api.rb`: signs requests, verifies responses, and maps contract statuses to retry, fail, split or stop; `410` counts only if signed or over verified TLS (depends on T024, T027)
- [X] T032 Implement `Outgoing::Recorder` in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/recorder.rb`: writes content-free outbox rows in the caller's transaction, assigns lanes and skips the operation recorded in the apply context (R3, R4) (depends on T017)
- [X] T033 [P] Implement the thread-local apply context that identifies the exact operation being applied in `plugins/discourse-community-links/lib/discourse_community_links/incoming/apply_context.rb` (R4)
- [X] T034 Implement the sender in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/send_deliveries.rb` and `plugins/discourse-community-links/lib/discourse_community_links/outgoing/batch.rb`: `SKIP LOCKED` claims, one batch in flight per lane, `LinkGate` around each attempt, a per-type builder run just before sending, contract retry delays and the 7-day give-up (FR-024, FR-041) (depends on T031, T032, T022, T021)
- [X] T035 Implement `POST /deliveries` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/deliveries_controller.rb`: schema check, per-item results, direction and pause checks, duplicate detection, store and answer `202` (FR-038, FR-039) (depends on T029, T030, T018)
- [X] T036 Implement `Incoming::Applier` with a handler registry in `plugins/discourse-community-links/lib/discourse_community_links/incoming/applier.rb` and its worker in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/apply_deliveries.rb`: re-checks through `LinkGate`, per-topic mutex and order, 4 slots per link and 6 per site, 10-second work limit, payload erased when finished (FR-038, FR-040, FR-042) (depends on T035, T033)
- [X] T037 Add the retry sweep in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/sweep_deliveries.rb` and the 30-day clean-up in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/clean_up_deliveries.rb`, requeueing rows left by a dead worker and listing expired rows as failed (depends on T034, T036)

### Test harness

- [X] T038 Build two-site support in `plugins/discourse-community-links/spec/support/two_sites.rb`: both ends in the multisite test databases, real signed requests routed in process, simulated downtime, lost answers and paused workers, and a helper that activates a link and bridge directly from fabricators (depends on T036, T034)
- [X] T039 Build hostile-partner support in `plugins/discourse-community-links/spec/support/hostile_partner.rb`: a sender holding valid keys that can forge any field, replay, redirect and change DNS answers (depends on T038)
- [X] T040 [P] Cover transport in `plugins/discourse-community-links/spec/two_sites/transport_spec.rb`: duplicate, lost answer, downtime, retry timing, a second link unaffected by a busy one, and nothing sent, accepted or applied while the feature is off (depends on T038)
- [X] T041 [P] Cover transport abuse in `plugins/discourse-community-links/spec/hostile_partner/transport_spec.rb`: altered body, wrong recipient, reflected message, old and future times, oversized body, replay after duplicate records expire (depends on T039)

**Checkpoint**: Two fabricated links exchange a signed no-op delivery; every refusal is tested

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: Two admins link their sites with a one-time code. Nothing is shared yet.

**Independent Test**: Create an invitation on one site and accept it on the other. Both show an active link and no content has crossed.

### Tests for User Story 1 ⚠️

- [X] T042 [P] [US1] Write two-site specs for linking, a lost final answer, expired, used and cancelled codes, a code used by another site, re-linking after removal, and the link limit in `plugins/discourse-community-links/spec/two_sites/linking_spec.rb`
- [X] T043 [P] [US1] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/handshake_spec.rb`: no outbound request before the proof passes, address in the request ignored, identical failures, attempt limits, own or duplicate identity refused, changed identity on refresh refused
- [X] T044 [P] [US1] Write request specs in `plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb`, `plugins/discourse-community-links/spec/requests/admin/invitations_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/admin/acceptances_controller_spec.rb`: contract statuses, moderators and category managers get 404, `code` returned once and absent from logs
- [X] T045 [P] [US1] Write a system spec with page objects for invite, host approval, accept and the link list in `plugins/discourse-community-links/spec/system/link_communities_spec.rb`

### Implementation for User Story 1

- [X] T046 [P] [US1] Create the Invitation model in `plugins/discourse-community-links/app/models/discourse_community_links/invitation.rb`, applying the data-model.md rules for `Invitation.uid`, `Invitation.link_id`, `Invitation.direction`, `Invitation.partner_url`, `Invitation.display_name`, `Invitation.handle`, `Invitation.encrypted_code_key`, `Invitation.encrypted_exchange_state`, `Invitation.status` and `Invitation.expires_at`
- [X] T047 [P] [US1] Implement link code generation, parsing, checksum and key derivation in `plugins/discourse-community-links/lib/discourse_community_links/crypto/link_code.rb` per contracts/partner-protocol.md "Linking"
- [X] T048 [US1] Implement the handshake transcript, proofs and state changes in `plugins/discourse-community-links/lib/discourse_community_links/handshake.rb`: proof checked before any outbound request, contact only with the address the local admin typed, repeatable `accept` (FR-002–006) (depends on T046, T047)
- [X] T049 [US1] Implement `preview`, `accept` and `challenge` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/handshakes_controller.rb` with their attempt limits and a single `404 not_available` for every failure (depends on T048)
- [X] T050 [P] [US1] Implement the address check in `plugins/discourse-community-links/app/services/discourse_community_links/link/check_address.rb`, returning the private host and range that would become reachable without contacting it (FR-057)
- [X] T051 [US1] Implement inviting in `plugins/discourse-community-links/app/services/discourse_community_links/link/invite.rb` and cancelling in `plugins/discourse-community-links/app/services/discourse_community_links/link/cancel_invitation.rb`, with the `community_links_max_links` check under a mutex and host approvals attached to the invitation (FR-001, FR-002) (depends on T046, T047, T050)
- [X] T052 [US1] Implement preview in `plugins/discourse-community-links/app/services/discourse_community_links/link/preview_acceptance.rb` and acceptance in `plugins/discourse-community-links/app/services/discourse_community_links/link/accept.rb`, with the background exchange in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/connect_link.rb` reporting by MessageBus to the admin; host approvals move to the link on activation (FR-003, FR-004) (depends on T048, T050)
- [X] T053 [P] [US1] Implement host approval and withdrawal in `plugins/discourse-community-links/app/services/discourse_community_links/link/approve_host.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/link/withdraw_host_approval.rb`, honouring the operator switch (FR-057, FR-060)
- [X] T054 [P] [US1] Implement changing the handle, leaving existing usernames alone, in `plugins/discourse-community-links/app/services/discourse_community_links/link/update.rb`
- [X] T055 [US1] Implement signed `GET /site` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/sites_controller.rb` and the daily refresh in `plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_details.rb` and `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/refresh_partner_details.rb`: logo through `Outbound::Client`, new private hosts left pending, changed identity or address refused with an admin alert (FR-006, FR-010) (depends on T052)
- [X] T056 [P] [US1] Expire old invitations and erase their key material in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/expire_invitations.rb`
- [X] T057 [P] [US1] Add a problem check for a changed base URL or undecryptable keys in `plugins/discourse-community-links/app/services/problem_check/community_links_stopped.rb` (R2, R15)
- [X] T058 [P] [US1] Create the link, invitation and approved-host serializers in `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb`, `plugins/discourse-community-links/app/serializers/discourse_community_links/invitation_serializer.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/approved_host_serializer.rb`, with FR-007 fields and no key material
- [X] T059 [US1] Implement the admin controllers in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/address_checks_controller.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/invitations_controller.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/acceptances_controller.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/hosts_controller.rb` per contracts/site-http.md "Admin" (rotation, revocation and removal arrive with their stories) (depends on T051, T052, T053, T054, T058)
- [X] T060 [US1] Wire US1 routes behind `AdminConstraint`, partner routes, jobs and the admin plugin page in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T059, T049, T055)
- [X] T061 [US1] Build the admin route map `plugins/discourse-community-links/admin/assets/javascripts/admin/community-links-route-map.js` and the Links tab, with empty, list, pending and removed states, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links.js` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links.gjs` (depends on T060) — *built as four route templates in `admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links/`*
- [X] T062 [P] [US1] Build the shared host-approval step (host, range, HTTP choice) in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/host-approval.gjs`
- [X] T063 [US1] Build the FormKit invite form, with the code shown once, and the accept form, with partner preview, in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/invite-form.gjs` and `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/accept-form.gjs` (depends on T061, T062)
- [X] T064 [US1] Build link details with handle and hosts in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/link-details.gjs`, with styles in `plugins/discourse-community-links/assets/stylesheets/common/admin.scss` (depends on T061, T062)
- [X] T065 [P] [US1] Add QUnit tests for the invite, accept and host-approval components in `plugins/discourse-community-links/test/javascripts/components/admin-linking-test.gjs` (depends on T063)

**Checkpoint**: Quickstart scenario 1 passes. Two sites are linked and nothing has crossed

---

## Phase 4: User Story 2 - Bridge a category (Priority: P1)

**Goal**: The people who run two categories review the same terms and both agree before anything flows.

**Independent Test**: Propose as a category moderator, accept on the partner site, and check the active terms, excluded subcategories and refusals. Copied topics and subcategory posts (acceptance scenarios 5 and 6 and the backfill) become visible once US3 is in place.

### Tests for User Story 2 ⚠️

- [X] T066 [P] [US2] Write two-site specs for propose, accept, decline, changed terms, old digest, independent pause, audience narrowing, category deletion and moderator-list exchange in `plugins/discourse-community-links/spec/two_sites/bridging_spec.rb`
- [X] T067 [P] [US2] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/bridging_spec.rb`: acceptance with a different digest, another link's bridge, guessed category uid, undoing a local pause, moderators from another bridge, no excluded subcategory name in any response
- [X] T068 [P] [US2] Write request specs in `plugins/discourse-community-links/spec/requests/bridges_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/category_offers_controller_spec.rb`: authority on every read and write, partner moderators refused, 409 with a fresh review
- [X] T069 [P] [US2] Write specs proving shadows cannot sign up, be invited, reset a password, log in, use external login, be impersonated, get an API key or join a group in `plugins/discourse-community-links/spec/requests/shadow_account_spec.rb` (FR-044)
- [X] T070 [P] [US2] Write a system spec for review, proposal, acceptance and pause, including keyboard use, in `plugins/discourse-community-links/spec/system/bridge_category_spec.rb`

### Implementation for User Story 2

- [X] T071 [P] [US2] Create the CategoryOffer model in `plugins/discourse-community-links/app/models/discourse_community_links/category_offer.rb`, applying the data-model.md rules for `CategoryOffer.link_id` and `CategoryOffer.category_id`
- [X] T072 [P] [US2] Create the RemoteIdentity model in `plugins/discourse-community-links/app/models/discourse_community_links/remote_identity.rb`, applying the data-model.md rules for `RemoteIdentity.link_id`, `RemoteIdentity.remote_uid`, `RemoteIdentity.user_id`, `RemoteIdentity.state` and `RemoteIdentity.kind`
- [X] T073 [P] [US2] Create the LocalPerson model in `plugins/discourse-community-links/app/models/discourse_community_links/local_person.rb`, applying the data-model.md rules for `LocalPerson.link_id`, `LocalPerson.user_id` and `LocalPerson.uid`
- [X] T074 [P] [US2] Create the BridgeModerator model in `plugins/discourse-community-links/app/models/discourse_community_links/bridge_moderator.rb`, applying the data-model.md rules for `BridgeModerator.bridge_id`, `BridgeModerator.remote_identity_id`, `BridgeModerator.status`, `BridgeModerator.blocked_at` and `BridgeModerator.last_confirmed_at`
- [X] T075 [US2] Implement creating and updating shadow accounts in `plugins/discourse-community-links/lib/discourse_community_links/identity/shadow_accounts.rb` with free-name selection and never an existing account (FR-043, FR-044, R7) (depends on T072)
- [X] T076 [US2] Protect shadows with patches in `plugins/discourse-community-links/lib/discourse_community_links/patches/user.rb`, `plugins/discourse-community-links/lib/discourse_community_links/patches/default_current_user_provider.rb`, `plugins/discourse-community-links/lib/discourse_community_links/patches/group_user.rb` and `plugins/discourse-community-links/lib/discourse_community_links/patches/clean_up_unused_staged_users.rb`, each with a spec that behaviour is unchanged when the plugin is off (R7) (depends on T075, T074)
- [X] T077 [P] [US2] Refuse partner-moderator groups as category moderation groups in `plugins/discourse-community-links/lib/discourse_community_links/patches/category_moderation_group.rb` (R8)
- [X] T078 [P] [US2] Implement `BridgeAuthority` in `plugins/discourse-community-links/lib/discourse_community_links/bridge_authority.rb`: admins, or moderation-group members while category group moderation is on; partner-moderator groups ignored (FR-011)
- [X] T079 [US2] Implement the partner category catalogue in `plugins/discourse-community-links/lib/discourse_community_links/partner_catalog.rb` and signed `GET /categories` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/categories_controller.rb`, listing only unrestricted or offered categories (FR-013) (depends on T071)
- [X] T080 [US2] Implement covered and excluded subcategories, matching-subcategory creation within nesting limits, and the fallback to the bridged category in `plugins/discourse-community-links/lib/discourse_community_links/bridged_tree.rb` (FR-016, FR-017) (depends on T014)
- [X] T081 [US2] Implement the review and terms digest in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/review.rb`: both audiences, wider-audience warning, subcategories, partner-moderator powers and topics to copy (FR-015) (depends on T079, T080, T078)
- [X] T082 [US2] Implement proposing, accepting and declining in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/propose.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/bridge/accept.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/decline.rb`: ancestor and descendant check under a mutex, activation on the same digest, creation of the staff-visible, ownerless moderator group (FR-012, FR-014, FR-018, FR-052) (depends on T081)
- [X] T083 [US2] Implement changing terms, pausing, resuming and removing in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/change_terms.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/bridge/pause.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/bridge/resume.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/remove.rb` (FR-012, FR-019, FR-069) (depends on T082)
- [X] T084 [P] [US2] Implement offering and withdrawing a restricted category in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/offer_category.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/withdraw_offer.rb` (depends on T071, T078)
- [X] T085 [US2] Implement the `bridge.*` builders and handlers in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/bridge_messages.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/bridge.rb`, treating the named person as a claim (depends on T083)
- [X] T086 [US2] Watch category permission changes and deletion in `plugins/discourse-community-links/lib/discourse_community_links/category_watcher.rb`: pause with reason `audience_changed`, send bridge managers a system message, remove the bridge of a deleted category (FR-020) (depends on T083)
- [X] T087 [US2] Implement the `person.updated` builder and handler in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/person_snapshot.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/person.rb`, omitting hidden names and all email values (FR-047, FR-051) (depends on T075, T073)
- [X] T088 [US2] Exchange partner moderators in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/moderator_list.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/moderators.rb`: moderation groups plus staff (Q2), `person.updated` sent before a person is first listed, changes sent when a role changes, group membership display only, blocks preserved (FR-053) (depends on T074, T087, T082)
- [X] T089 [US2] Send the full moderator list daily and end entries unconfirmed for 3 days in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/reconcile_moderators.rb` (FR-053) (depends on T088)
- [X] T090 [P] [US2] Warn admins when category group moderation is off while bridges exist in `plugins/discourse-community-links/app/services/problem_check/community_links_group_moderation.rb`
- [X] T091 [P] [US2] Create the bridge and bridge-review serializers in `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_serializer.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_review_serializer.rb`
- [X] T092 [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/category_offers_controller.rb` per contracts/site-http.md "Bridge managers" (depends on T081, T083, T084, T091)
- [X] T093 [US2] Wire US2 routes, category events, patches, handlers and the `community_link_can_manage` category field in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T092, T085, T086, T088, T087, T076, T077)
- [X] T094 [US2] Build the bridge screen for all states in contracts/site-http.md "Screens" in `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/community-links-bridge.js`, `plugins/discourse-community-links/assets/javascripts/discourse/templates/community-links-bridge.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/bridge-review.gjs`, with styles in `plugins/discourse-community-links/assets/stylesheets/common/bridge.scss` (depends on T093)
- [X] T095 [US2] Add the category menu entry in `plugins/discourse-community-links/assets/javascripts/discourse/api-initializers/community-links-category-menu.gjs`, and show every bridge with managers, audience, pause and remove in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/link-details.gjs` (FR-069) (depends on T094)
- [X] T096 [P] [US2] Add QUnit tests for each bridge-screen state in `plugins/discourse-community-links/test/javascripts/components/bridge-review-test.gjs` (depends on T094)

**Checkpoint**: Two managers can agree, change, pause and end a bridge. No topic content crosses yet

---

## Phase 5: User Story 3 - Hold one conversation from two sites (Priority: P1)

**Goal**: Topics, replies, edits, status and deletions flow both ways under remote identities, and nothing private leaves.

**Independent Test**: On an active two-way bridge, create, reply, edit and delete from each side and compare the topics.

### Tests for User Story 3 ⚠️

- [X] T097 [P] [US3] Write two-site specs for acceptance scenarios 1–4, tags, status changes, one-way bridges and US2 scenarios 5 and 6 in `plugins/discourse-community-links/spec/two_sites/conversation_spec.rb`
- [X] T098 [P] [US3] Write leak specs in `plugins/discourse-community-links/spec/two_sites/leaks_spec.rb`: every unshareable kind, hidden tags, and hide, delete, move and permission changes made between recording and sending or between retries (FR-023–026, SC-007)
- [X] T099 [P] [US3] Write specs for crossed replies, crossed edits, missing parents and late arrival, echo prevention, and splits, merges and moves to another bridge in `plugins/discourse-community-links/spec/two_sites/order_and_conflicts_spec.rb`
- [X] T100 [P] [US3] Write backfill specs for both choices, one-way directions, original dates, zero notifications and emails, and Q5 in `plugins/discourse-community-links/spec/two_sites/backfill_spec.rb`
- [X] T101 [P] [US3] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/conversation_spec.rb`: guessed, private and other-bridge references answer identically; our members as author; false moderator; `site` editing text; rendered markup; mentions of groups, `@here` and namesakes
- [X] T102 [P] [US3] Write a system spec for badge, remote user card and stopped notice in `plugins/discourse-community-links/spec/system/shared_conversation_spec.rb`

### Implementation for User Story 3

- [X] T103 [P] [US3] Add the generic `:post_alerter_mention_targets` modifier in app/services/post_alerter.rb, with specs in spec/services/post_alerter_spec.rb; describe it by mechanism only (R1)
- [X] T104 [P] [US3] Implement `Outgoing::ReferenceEncoder` in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/reference_encoder.rb`: markers for mentions, quotes, shared-post links and uploads; code blocks ignored; invisible hashtags made plain; relative links made absolute (R10)
- [X] T105 [US3] Implement `Outgoing::SnapshotBuilder` for topics and posts in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/snapshot_builder.rb`: checks `Shareability`, filters tags by audience, omits everything the contract says is never sent, cancels or withdraws items that stopped being shareable (FR-024, FR-026, FR-047) (depends on T104)
- [X] T106 [US3] Record local topic and post changes in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/event_listener.rb`: create, edit, tag, category, status, delete and recover, plus a model callback for hiding and unhiding; skip later system edits and edits not allowed by FR-029, listing the latter as exceptions (F9, F11, Q1) (depends on T105)
- [X] T107 [US3] Follow topic moves, private-message conversion, subcategory permission changes, splits and merges in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/sharing_watcher.rb`, sending `topic.sharing_stopped`, `topic.sharing_resumed` and `post.unshared` without a reason; posts made while stopped stay unshared (FR-025, F10, Q4) (depends on T106)
- [X] T108 [P] [US3] Implement `Incoming::ContentRules` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/content_rules.rb` with exactly the R9 table, and `plugins/discourse-community-links/spec/lib/incoming/post_validator_guard_spec.rb`, which fails if `PostValidator` gains an unlisted rule (FR-031, FR-032)
- [X] T109 [P] [US3] Implement `Incoming::PostingGuardian` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/posting_guardian.rb`, limited to this bridge's tree and ignoring slow mode (R9)
- [X] T110 [P] [US3] Implement `Incoming::AuthorResolver` for remote identities in `plugins/discourse-community-links/lib/discourse_community_links/incoming/author_resolver.rb`: only the sender's members, a suspended or silenced shadow refused; leave the connected-account steps of data-model.md "Author lookup" to T175
- [X] T111 [P] [US3] Implement `Incoming::ReferenceResolver` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/reference_resolver.rb`, filling `SharedPost.notifiable_user_ids` and falling back to plain text or a link to the original; files show a link to the original post until US5 (FR-034)
- [X] T112 [P] [US3] Implement `Incoming::ActorPolicy` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/actor_policy.rb`: allowed actor per type from the contract, moderators from local `BridgeModerator` records only, `site` limited to the sender's own items (FR-029, Q3)
- [X] T113 [US3] Implement version checks and home-wins conflict handling in `plugins/discourse-community-links/lib/discourse_community_links/incoming/conflict_policy.rb`, using data-model.md `SharedTopic.version`, `SharedTopic.last_home_change_version`, `SharedPost.version` and `SharedPost.last_home_change_version`, and sending `post.settled` or the home state (FR-035, R4)
- [X] T114 [US3] Implement topic handlers (create, update, status, delete, recover, sharing stopped and resumed) in `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/topic.rb`, with `not_shared` for any unknown reference (FR-022, FR-028) (depends on T108, T109, T110, T111, T112, T113)
- [X] T115 [US3] Implement post handlers (create, update, settled, withdrawn, restored, unshared) in `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/post.rb`, with recoverable deletions and parent waiting of 10 × 30 seconds that does not block the lane (FR-022, FR-026, FR-040, FR-055) (depends on T114)
- [X] T116 [US3] Implement `topic.order` in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/topic_order.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/topic_order.rb`, changing `sort_order` of shared posts only and honouring data-model.md `SharedTopic.order_version` (FR-027, F12) (depends on T115)
- [X] T117 [US3] Limit notifications for partner-written text to resolved people in `plugins/discourse-community-links/lib/discourse_community_links/incoming/notification_filter.rb` using the new modifier; no groups, `@here` or `@all` (FR-034) (depends on T103, T111)
- [X] T118 [US3] Restrict link previews, quotes and oneboxes in partner text to what the bridged audience can see, with `plugins/discourse-community-links/spec/lib/incoming/preview_leak_spec.rb` covering topics in the same restricted category and other private categories, in `plugins/discourse-community-links/lib/discourse_community_links/incoming/preview_policy.rb` (FR-033) (depends on T111)
- [X] T119 [US3] Implement backfill in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/backfill_bridge.rb` on the `low` queue, started on acceptance: newest topics up to the setting, all shareable posts, original dates, no notifications, Q5 exclusions (FR-021) (depends on T115, T106)
- [X] T120 [US3] Send and apply anonymisation and erasure in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/person_lifecycle.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/person_lifecycle.rb`, queued before the `LocalPerson` row goes and limited to content whose home is that partner (FR-051) (depends on T087, T115)
- [X] T121 [US3] Serve signed `GET /avatars/:person_uid` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/files_controller.rb` and copy avatars in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/copy_avatar.rb`, refreshed when the digest changes (FR-043, FR-051) (depends on T087)
- [X] T122 [US3] Report final apply failures with `delivery.failed` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/failure_reporter.rb`, and implement retry in `plugins/discourse-community-links/app/services/discourse_community_links/link/retry_delivery.rb` (SC-003, R14) (depends on T115)
- [X] T123 [US3] Provide the basic failure list with retry in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb`, `plugins/discourse-community-links/app/serializers/discourse_community_links/failed_delivery_serializer.rb` and the Activity tab `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-activity.gjs`, showing codes and times but no content (FR-070, part) (depends on T122)
- [X] T124 [US3] Add `community_link` to the post, topic view and user serializers in `plugins/discourse-community-links/lib/discourse_community_links/serializer_extensions.rb`, loaded in one query per page with an N+1 spec; update the matching TypeScript `Fields` interface and type test for any affected core model that has one (FR-045)
- [X] T125 [US3] Wire US3 events, handlers, serializers, routes and jobs in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T107, T116, T117, T118, T119, T120, T121, T123, T124)
- [X] T126 [US3] Build the "via" badge in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/via-badge.gjs`, registered in `plugins/discourse-community-links/assets/javascripts/discourse/api-initializers/community-links-post.gjs`, and the "Member of" line in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-metadata/community-links-membership.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-profile-secondary/community-links-membership.gjs` (FR-045) (depends on T125)
- [X] T127 [US3] Build the topic notice for stopped and ended sharing in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/shared-until-notice.gjs`, with styles in `plugins/discourse-community-links/assets/stylesheets/common/topic.scss` (depends on T125)
- [X] T128 [P] [US3] Add QUnit tests for the badge, membership line and notice in `plugins/discourse-community-links/test/javascripts/components/shared-conversation-test.gjs` (depends on T126, T127)
- [X] T129 [US3] Add a repeatable apply benchmark in `plugins/discourse-community-links/script/apply_benchmark.rb`, measure 20 changes per second for 30 minutes, tune the worker constants if needed and record the result in `plugins/discourse-community-links/README.md` (SC-006) (depends on T125)

**Checkpoint**: Quickstart scenarios 2 and 3 pass. One conversation runs on both sites

---

## Phase 6: User Story 4 - End or suspend sharing (Priority: P1)

**Goal**: Removing a link stops everything at once; the copies stay, with a notice.

**Independent Test**: Remove a link while deliveries are waiting on both sides, and confirm that none is sent or applied afterwards.

### Tests for User Story 4 ⚠️

- [X] T130 [P] [US4] Write two-site specs for removal with waiting and in-flight work, an unreachable partner, the partner learning from a refusal, bridge pause and removal, old posts still readable, and re-linking in `plugins/discourse-community-links/spec/two_sites/stopping_spec.rb` (SC-010)
- [X] T131 [P] [US4] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/stopping_spec.rb`: sending after removal with old timestamps, forged `410` over plain HTTP, replayed removal notice, posting as a former identity
- [X] T132 [P] [US4] Write a system spec for removing a link and seeing the notice in `plugins/discourse-community-links/spec/system/end_sharing_spec.rb`

### Implementation for User Story 4

- [X] T133 [US4] Implement link removal in `plugins/discourse-community-links/app/services/discourse_community_links/link/remove.rb`: commit status, wait for in-flight work, cancel waiting rows, end bridges, moderators and shared records, then report success (FR-065, R13)
- [X] T134 [US4] Deliver the signed removal notice for up to 7 days in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/end_link.rb`, the only message allowed after removal, then erase keys (FR-005, FR-065) (depends on T133)
- [X] T135 [US4] Handle `link.removed`, and a trusted `410`, with the same stop in `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/link.rb` (FR-066) (depends on T133)
- [X] T136 [US4] Verify and complete the switched-off and `rekey_required` behaviour of every job, route, hook, patch and serializer in `plugins/discourse-community-links/spec/integration/feature_disabled_spec.rb` (FR-068)
- [X] T137 [US4] Add `DELETE /links/:id` to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and wire the route and handler in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T134, T135)
- [X] T138 [US4] Add the remove action, with a confirmation dialog explaining what stays, to `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/link-details.gjs`, and show "shared until" dates for ended links and bridges in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/shared-until-notice.gjs` (FR-067) (depends on T137)
- [X] T139 [US4] Review phases 1–6 against the spec's trust model and FR-004–006, FR-023–039, FR-044, FR-057–060 and FR-065, fix what is found, and record findings in specs/001-community-links/security-review.md; an independent human review must also sign it before beta (depends on T138)
- [X] T140 [US4] Run quickstart scenarios 1–4 on two installations and record results in specs/001-community-links/quickstart.md (depends on T139)

**Checkpoint**: Beta scope complete (8 Feb 2027): US1–US4, staff logs, failure list, security review

---

## Phase 7: User Story 5 - Keep images and attachments working (Priority: P2)

**Goal**: The receiving site serves its own copies of images and files.

**Independent Test**: Mirror a post with an image and a file, take the sending site offline, and confirm both still open on the receiving site.

### Tests for User Story 5 ⚠️

- [X] T141 [P] [US5] Write two-site specs for images, files, protected uploads, oversized and disallowed files, edits, retries and files returning home in `plugins/discourse-community-links/spec/two_sites/attachments_spec.rb`
- [X] T142 [P] [US5] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/attachments_spec.rb`: redirects to unapproved, loopback and metadata addresses, DNS changes, more than 3 redirects, checksum mismatch, endless body, file uid of a private post (SC-009)

### Implementation for User Story 5

- [X] T143 [P] [US5] Create the SharedFile model, with SHA-256 computed once per upload, in `plugins/discourse-community-links/app/models/discourse_community_links/shared_file.rb`, applying the data-model.md definition of `SharedFile.uid` and `SharedFile.sha256`
- [X] T144 [P] [US5] Create the MediaCopy model in `plugins/discourse-community-links/app/models/discourse_community_links/media_copy.rb`, applying the data-model.md rules for `MediaCopy.link_id`, `MediaCopy.partner_file_uid` and `MediaCopy.status`
- [X] T145 [US5] Implement signed `GET /files/:uid` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/files_controller.rb` and `plugins/discourse-community-links/lib/discourse_community_links/media/file_access.rb`: shareability checked at that moment, the owning post of a protected upload also shareable, stream or short-lived redirect (FR-063, F16) (depends on T143)
- [X] T146 [US5] Send `file` and `returned_file` references from `plugins/discourse-community-links/lib/discourse_community_links/outgoing/reference_encoder.rb` (depends on T143, T144)
- [X] T147 [US5] Implement the copier in `plugins/discourse-community-links/lib/discourse_community_links/media/copier.rb`: allowed hosts only, at most 3 checked redirects, size limit while reading, SHA-256, then `UploadCreator` with the link's limit replacing core's (FR-061, FR-062, F15) (depends on T144)
- [X] T148 [US5] Copy files in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/copy_file.rb` and replace placeholders silently in `plugins/discourse-community-links/lib/discourse_community_links/media/post_updater.rb`, tracking data-model.md `SharedPost.unresolved_media`, applying local upload protection, reusing earlier copies and creating no echo (FR-063, FR-064) (depends on T147)
- [X] T149 [US5] Replace the interim link in `plugins/discourse-community-links/lib/discourse_community_links/incoming/reference_resolver.rb` with a translated placeholder linking to the original post, never the partner's file address (FR-064) (depends on T148)
- [X] T150 [US5] Wire the file route, `register_upload_in_use` and copy retries, and list failed files in `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/plugin.rb`, `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/sweep_deliveries.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb` (depends on T145, T146, T149)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Moderate a shared conversation once (Priority: P2)

**Goal**: Moderation and flags travel; partner moderators have power over mirrored items only.

**Independent Test**: Close, unlist, delete and restore mirrored items from the partner side; raise and resolve a flag; confirm that no non-mirrored topic can be affected.

### Tests for User Story 6 ⚠️

- [X] T151 [P] [US6] Write two-site specs for mirrored actions and their recorded actor, role loss without a new post, recoverable deletions (FR-055), flags in both directions, first resolution wins, one-way bridges and local blocks in `plugins/discourse-community-links/spec/two_sites/moderation_spec.rb`
- [X] T152 [P] [US6] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/moderation_spec.rb`: false moderators, targets outside the bridge, blocked moderators re-listed, account penalties, reporter details in any payload
- [X] T153 [P] [US6] Write a permission-matrix spec in `plugins/discourse-community-links/spec/lib/guardian_extensions_spec.rb` covering every allowed and refused power in R8, on shared and unshared topics of the same category, while paused, blocked, unlinked and disabled; it also fails if core adds an unclassified group-moderator alias
- [X] T154 [P] [US6] Write a system spec for a connected partner moderator closing a shared topic and handling a flag in `plugins/discourse-community-links/spec/system/partner_moderation_spec.rb`

### Implementation for User Story 6

- [X] T155 [P] [US6] Add the generic `:reviewable_viewable_by_conditions` modifier in app/models/reviewable.rb, with specs in spec/models/reviewable_spec.rb: it can reach users who are neither staff nor category moderators, and visibility limits still apply (R1, F13)
- [X] T156 [US6] Implement `GuardianExtensions` in `plugins/discourse-community-links/lib/discourse_community_links/guardian_extensions.rb`: `super` first, then the powers in R8 for active shared items the person can already see (FR-052, F2–F4)
- [X] T157 [P] [US6] Refuse moves outside the bridged tree by partner moderators in `plugins/discourse-community-links/lib/discourse_community_links/patches/post_revisor.rb` (FR-052)
- [X] T158 [P] [US6] Hide reporter, note and conversation from partner moderators in `plugins/discourse-community-links/lib/discourse_community_links/patches/reviewable_score_serializer.rb` (FR-056)
- [X] T159 [P] [US6] Create the SharedFlag model in `plugins/discourse-community-links/app/models/discourse_community_links/shared_flag.rb`, applying the data-model.md rules for `SharedFlag.reason`, `SharedFlag.status`, `SharedFlag.outcome`, `SharedFlag.raised_by_side` and `SharedFlag.resolved_by_side`, with no reporter or note column
- [X] T160 [US6] Raise and resolve flags in both directions in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/flag_messages.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/flag.rb`: two-way bridges only, reason category only, same content outcome, no account penalties, no loop (FR-056) (depends on T159)
- [X] T161 [US6] Give partner moderators access to review items of shared posts in `plugins/discourse-community-links/lib/discourse_community_links/review_queue_access.rb` using the new modifier (depends on T155, T156, T158)
- [X] T162 [P] [US6] Implement blocking and unblocking in `plugins/discourse-community-links/app/services/discourse_community_links/moderator/block.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/moderator/unblock.rb` (FR-054)
- [X] T163 [US6] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/bridge_moderators_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_moderator_serializer.rb`, with request specs in `plugins/discourse-community-links/spec/requests/bridge_moderators_controller_spec.rb` (depends on T162)
- [X] T164 [US6] Wire the guardian, patches, flag events, handlers, routes and the topic field `can_moderate` in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T156, T157, T160, T161, T163)
- [X] T165 [US6] Add the partner-moderator list with block and unblock to the bridge screen in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/partner-moderators.gjs`, with QUnit tests in `plugins/discourse-community-links/test/javascripts/components/partner-moderators-test.gjs` (depends on T164)

**Checkpoint**: Quickstart scenario 6 passes. Scenario steps that need a partner moderator to sign in locally use a fabricated connection until US7

---

## Phase 9: User Story 7 - Be yourself on both sites (Priority: P2)

**Goal**: Members connect their two accounts once, and later mirrored posts are their own.

**Independent Test**: Connect a test person's accounts and mirror a post; then try to have the partner post as a different local member who never connected.

### Tests for User Story 7 ⚠️

- [X] T166 [P] [US7] Write two-site specs for connecting, attribution only after connecting, disconnecting from either side, each suspension rule in FR-050 and link removal in `plugins/discourse-community-links/spec/two_sites/connections_spec.rb`
- [X] T167 [P] [US7] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/connections_spec.rb`: matching email or username, unapproved completion, reused, expired and swapped codes, another person's session (SC-008)
- [X] T168 [P] [US7] Write request specs in `plugins/discourse-community-links/spec/requests/connections_controller_spec.rb`: CSRF, security headers, redirects only to the stored partner address, staff and shadows refused
- [X] T169 [P] [US7] Write a system spec for the prompt, approval page and preferences in `plugins/discourse-community-links/spec/system/connect_accounts_spec.rb`

### Implementation for User Story 7

- [X] T170 [P] [US7] Create the AccountConnection model in `plugins/discourse-community-links/app/models/discourse_community_links/account_connection.rb`, applying the data-model.md rules for `AccountConnection.link_id`, `AccountConnection.user_id`, `AccountConnection.remote_identity_id`, `AccountConnection.status`, `AccountConnection.connected_at`, `AccountConnection.ended_at` and `AccountConnection.ended_by`
- [X] T171 [P] [US7] Create the ConnectionAttempt model, storing hashes only, in `plugins/discourse-community-links/app/models/discourse_community_links/connection_attempt.rb`, applying the data-model.md rules for `ConnectionAttempt.link_id`, `ConnectionAttempt.user_id`, `ConnectionAttempt.role`, `ConnectionAttempt.state_digest`, `ConnectionAttempt.session_digest`, `ConnectionAttempt.expires_at` and `ConnectionAttempt.used_at`
- [X] T172 [US7] Implement eligibility and calculated suspension in `plugins/discourse-community-links/lib/discourse_community_links/identity/connection_policy.rb` (FR-050) (depends on T170)
- [X] T173 [US7] Implement the flow in `plugins/discourse-community-links/app/services/discourse_community_links/connection/start.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/connection/approve.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/connection/complete.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/connection/end.rb` (FR-046, FR-048, R12) (depends on T172, T171)
- [X] T174 [US7] Handle `connection.complete` and `connection.ended` in `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/connection.rb`, activating only a locally approved attempt (depends on T173)
- [X] T175 [US7] Add steps 2–5 of data-model.md "Author lookup" to `plugins/discourse-community-links/lib/discourse_community_links/incoming/author_resolver.rb`, and give connected partner moderators their powers through the connection (depends on T172)
- [X] T176 [US7] End connections when a link is removed in `plugins/discourse-community-links/app/services/discourse_community_links/link/remove.rb` and when a person is erased in `plugins/discourse-community-links/lib/discourse_community_links/outgoing/person_lifecycle.rb` (FR-067) (depends on T170)
- [X] T177 [US7] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/connections_controller.rb`, the approval page `plugins/discourse-community-links/app/views/discourse_community_links/connections/show.html.erb` naming both accounts and the consequences, and `plugins/discourse-community-links/app/serializers/discourse_community_links/account_connection_serializer.rb` (depends on T173)
- [X] T178 [US7] Add `community_link_prompts` to the current user, and dismissal, in `plugins/discourse-community-links/lib/discourse_community_links/identity/connection_prompts.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/connection/dismiss_prompt.rb` (FR-049) (depends on T172)
- [X] T179 [US7] Wire US7 routes, handlers and the current-user field in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T174, T175, T176, T177, T178)
- [X] T180 [US7] Build the preferences page, with suspension reasons, in `plugins/discourse-community-links/assets/javascripts/discourse/preferences-community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/preferences/community-links.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/preferences/community-links.gjs`, and the dismissible prompt in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/connection-prompt.gjs`, with styles in `plugins/discourse-community-links/assets/stylesheets/common/connections.scss` (FR-048, FR-049) (depends on T179)
- [X] T181 [P] [US7] Add QUnit tests for the preferences page and prompt in `plugins/discourse-community-links/test/javascripts/components/connections-test.gjs` (depends on T180)

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 10: User Story 8 - Run links with confidence (Priority: P3)

**Goal**: Admins see health and failures, and can rotate or revoke a secret.

**Independent Test**: Cause failures and rotate secrets, then check that the pages and staff log reflect them.

### Tests for User Story 8 ⚠️

- [X] T182 [P] [US8] Write two-site specs for rotation during traffic, the 24-hour limit, simultaneous rotation, revocation and re-linking, and reconciliation in `plugins/discourse-community-links/spec/two_sites/operations_spec.rb`
- [X] T183 [P] [US8] Write hostile-partner specs in `plugins/discourse-community-links/spec/hostile_partner/rotation_spec.rb`: rotation with only the old link key, replayed rotation, any use of a revoked key
- [X] T184 [P] [US8] Extend `plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb` and add `plugins/discourse-community-links/spec/requests/admin/activity_controller_spec.rb` for rotation, revocation and activity, with no content or secrets in any response
- [X] T185 [P] [US8] Write a system spec for activity, retry, rotation and revocation in `plugins/discourse-community-links/spec/system/operate_links_spec.rb`

### Implementation for User Story 8

- [X] T186 [US8] Implement routine rotation in `plugins/discourse-community-links/app/services/discourse_community_links/link/rotate.rb` and signed `POST /rotations` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/rotations_controller.rb`: identity-key signatures, lower site uid wins, `Link.key_version` advanced per data-model.md, previous key erased after 24 hours by `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/erase_previous_keys.rb` (FR-008)
- [X] T187 [US8] Implement immediate revocation in `plugins/discourse-community-links/app/services/discourse_community_links/link/revoke.rb`: all keys erased, status `rekey_required`, a new code issued through an invitation tied to the link (FR-009)
- [X] T188 [US8] Accept a re-keying code for an existing link in `plugins/discourse-community-links/lib/discourse_community_links/handshake.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/link/accept.rb`, keeping its bridges and shared records (FR-009) (depends on T187)
- [X] T189 [P] [US8] Create the DailyStat model and its counters in `plugins/discourse-community-links/app/models/discourse_community_links/daily_stat.rb` and `plugins/discourse-community-links/lib/discourse_community_links/stats_recorder.rb`, applying the data-model.md rules for `DailyStat.link_id` and `DailyStat.date`
- [X] T190 [US8] Record sends, receipts, failures, delays and authorship without slowing delivery in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/aggregate_stats.rb`, `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/send_deliveries.rb` and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/apply_deliveries.rb` (depends on T189)
- [X] T191 [US8] Compare versions of topics changed in the last 48 hours in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/reconcile_versions.rb` and `plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/versions.rb`, resending or listing each difference (SC-003, R14)
- [X] T192 [P] [US8] Add the FR-072 reports, including time to first reply for bridged and other topics, in `plugins/discourse-community-links/lib/discourse_community_links/reports.rb`; do not use `register_stat` (R16)
- [X] T193 [US8] Extend activity with volumes, median delay, waiting hosts and paging in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/activity_serializer.rb` (FR-070) (depends on T190)
- [X] T194 [US8] Warn admins after 3 `not_verified` answers and about hosts waiting for approval in `plugins/discourse-community-links/app/services/problem_check/community_links_unhealthy.rb`
- [X] T195 [US8] Add rotation and revocation actions to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and wire US8 routes, handlers, reports and checks in `plugins/discourse-community-links/config/routes.rb` and `plugins/discourse-community-links/plugin.rb` (depends on T186, T188, T191, T192, T193, T194)
- [X] T196 [US8] Complete the Activity tab in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-activity.gjs`, and add rotate, revoke with the code shown once, and the "needs new code" state to `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links/link-details.gjs` (depends on T195)
- [X] T197 [P] [US8] Add QUnit tests for the activity page and the rotate and revoke dialogs in `plugins/discourse-community-links/test/javascripts/components/operate-links-test.gjs` (depends on T196)

**Checkpoint**: Quickstart scenario 8 passes. All stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release readiness for GA (22 Mar 2027)

- [X] T198 [P] Check every screen in contracts/site-http.md for keyboard use, focus movement, screen-reader names, contrast, meaning never carried by colour alone, and small screens; fix issues and add regression cases in `plugins/discourse-community-links/spec/system/accessibility_spec.rb` (FR-073)
- [X] T199 [P] Check that all text is translatable, in sentence case and without joined fragments in `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml` (FR-073)
- [X] T200 [P] Add an audit spec in `plugins/discourse-community-links/spec/integration/staff_log_and_privacy_spec.rb` that every FR-071 action is logged once and that logs, error rows and Sidekiq arguments contain no content, code, key or email value
- [X] T201 [P] Document setup, private hosts, `DISCOURSE_COMMUNITY_LINKS_ALLOW_PRIVATE_HOSTS`, copied databases and troubleshooting in `plugins/discourse-community-links/README.md`
- [ ] T202 Measure SC-002, SC-003 and SC-006 on two staging sites as described in quickstart.md "Release measurements" and record results in specs/001-community-links/quickstart.md — *open: SC-006 was measured on a development machine; the 1-hour and 24-hour runs need staging sites*
- [ ] T203 Repeat the security review for the whole feature, covering SC-007 to SC-010, and complete specs/001-community-links/security-review.md, including the independent sign-off (depends on T139) — *open: the review is done and its findings are fixed; the independent sign-off is missing*
- [X] T204 Run `bin/lint --fix` on all changed files and `pnpm lint:types`, and fix every report under `plugins/discourse-community-links/`
- [X] T205 Run all automated checks and all eight scenarios in specs/001-community-links/quickstart.md, correcting any command that no longer matches (depends on T204)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─▶ US4 ─▶ [beta] ─┬─▶ US5 ─┐
                                                              ├─▶ US6 ─┤
                                                              ├─▶ US7 ─┼─▶ Polish ─▶ [GA]
                                                              └─▶ US8 ─┘
```

- **Setup → Foundational**: T004 must finish before T026. Foundational blocks every story.
- **US1** needs only Foundational.
- **US2** can be built beside US1 with the fabricated link from T038; its manual demonstration needs US1.
- **US3** needs the shadow accounts, bridged tree and moderator records from US2.
- **US4**: T133, T134 and T135 need only Foundational and US1, so they can be pulled forward. The notice and the full independent test need US3.
- **US5, US6, US7 and US8** each need US1–US4 and not one another. T175 completes what US6 offers to connected moderators; US6 tests use a fabricated connection. T187 reuses the US1 handshake.

### Within each story

- Tests first, failing for the right reason; then models, plain classes and services, controllers, wiring, UI.
- The "(depends on …)" notes are the binding order; otherwise follow the ID order.
- Stories built at the same time share `plugin.rb`, `config/routes.rb`, the locale files, `reference_encoder.rb`, `reference_resolver.rb`, `activity_controller.rb` and `link-details.gjs`. Merge their wiring tasks one at a time.

### Parallel opportunities

- **Foundational**: after T009, models T012–T018; separately T019, T020, T026, T027, T030 and T033.
- **Each story**: all test tasks together, then its [P] models and classes.
- **After beta**: US5, US6, US7 and US8 by four developers.

## Parallel Examples

```bash
# US1
T042 T043 T044 T045            # specs
T046 T047 T050 T053 T054  # model, code, small services

# US2
T066 T067 T068 T069 T070
T071 T072 T073 T074 T077 T078

# US3
T097 T098 T099 T100 T101 T102
T103 T104 T108 T109 T110 T111 T112

# US4
T130 T131 T132

# US5
T141 T142
T143 T144

# US6
T151 T152 T153 T154
T155 T157 T158 T159 T162

# US7
T166 T167 T168 T169
T170 T171

# US8
T182 T183 T184 T185
T189 T192
```

---

## Implementation Strategy

### MVP first

1. Complete Setup and Foundational, then US1.
2. **Stop and validate** with quickstart scenario 1. This is the smallest demonstrable increment, but it shares no content.
3. The first release that is useful to members is the beta, US1–US4. Do not ship US3 without US4: content must not flow before there is a tested way to stop it.

### Incremental delivery

1. US1 → linked sites. US2 → agreed bridges. US3 → shared conversation. US4 → dependable stop, **beta**.
2. US5, US6, US7 and US8 in any order or in parallel, each behind the same setting.
3. Polish → **GA**. If time runs short, reduce scope from phases 7–10, never from the safety work in phases 2–6.

---

## Decisions made while generating tasks

- **Removal is in US4**, following the spec's stories; the plan's delivery order lists it with step 1. It can be pulled forward as noted above.
- **Outbox, inbox and sender are Foundational**, because bridge proposals (US2) and removal notices (US4) need them before conversations do.
- **Shadow accounts are in US2**, not with conversations as in plan step 3, because `BridgeModerator` records refer to a remote identity. The protocol's moderator lists hold only uids, so T088 sends `person.updated` first.
- **A basic failure list is in US3**, because the beta must show failures; US8 completes the page.
- **Bridge managers are notified by system message** (FR-020); the design does not name a channel.
- **Security findings go in `security-review.md`** in this feature's directory, so the open items are kept with the design.
- The product owner still needs to confirm the items in plan.md "Decisions Needing Review". Tasks follow the choices already made there. T175, T106 and T088 would change most.

## Notes

- Commit after each task or logical group. Every commit must leave the feature safe when `community_links_enabled` is off.
- Changes to core are limited to T103 and T155, plus type updates in T124. Do not change the JSON:API Kit.
- If a task shows that a contract or data-model.md is wrong, correct that document in the same change.

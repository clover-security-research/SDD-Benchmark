---

description: "Task list for Community Links — bridge categories between Discourse communities"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/partner-protocol.md, contracts/management-api.md, quickstart.md

**Tests**: Included. The plan (research R16, build order step 12) and quickstart.md require RSpec request/service/job/system specs, QUnit component tests, and a named security regression suite that "must exist and pass".

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Everything lives in the bundled plugin `plugins/discourse-community-links/` (plan.md → Project Structure). Backend: `app/`, `lib/`, `config/`, `db/migrate/`. Frontend: `assets/javascripts/discourse/`, `admin/assets/javascripts/discourse/`, `assets/stylesheets/`. Tests: `spec/`, `test/javascripts/`.
- Migration file names use a real generated timestamp in place of `<ts>`.
- "R<n>" refers to the numbered entry in research.md; "§<n>" to a section of the named contract; "FR-…"/"scenario n.m" to spec.md.

## Rules that apply to every task

- **Do not change the JSON:API Kit** (paths under the **JSON:API Kit** section of `CODEOWNERS`: `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/` and its spec/fixture paths). No task here needs it (research R2). If one turns out to, stop, explain what the Kit cannot do, and ask the engineer to contact `@discourse/dev-xp`; do not make the change.
- **Core is not modified** except where a task explicitly allows adding a generic, mechanism-named extension point with its own core spec (research R2, R8). No core table is altered.
- The partner site is a **separate party**: no task may relax the checks in contracts/partner-protocol.md §1 and §5.1, the send-time eligibility gate (R7), or the host policy (R11) to make something work. If a task cannot be completed inside those boundaries, stop and report.
- Field constraints come from data-model.md and are cited as `Entity.field`; do not restate or alter them in code comments or tasks.
- Load the named skill before the matching work: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-site-settings` (settings), `.skills/discourse-admin-ui` (admin UI), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (frontend), `.skills/discourse-writing-rspec-tests` (RSpec), `.skills/discourse-writing-js-tests` (QUnit), `.skills/discourse-writing-typescript` (typed model `Fields`).
- Strings are translatable, sentence case, in `plugins/discourse-community-links/config/locales/{server,client}.en.yml`. UI uses ui-kit `d-*` primitives, FormKit and BEM. Use `bin/rspec`, `bin/qunit`, `bin/lint`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton that loads, is off by default, and has somewhere to put everything else

- [X] T001 Create the plugin skeleton: `plugins/discourse-community-links/plugin.rb` (metadata, `enabled_site_setting :community_links_enabled`, engine require, empty `after_initialize`), `plugins/discourse-community-links/lib/discourse_community_links/engine.rb` (isolated engine, namespace `DiscourseCommunityLinks`) and `plugins/discourse-community-links/package.json`, following `plugins/boards` (research R1)
- [X] T002 [P] Define the six settings of research R14 (names, defaults, min/max, `hidden`, `shadowed_by_global`, area `community_links`, `community_links_enabled` using the enable validator) in `plugins/discourse-community-links/config/settings.yml`
- [X] T003 [P] Implement the enable validator that refuses turning `community_links_enabled` on while `enable_category_group_moderation` is off, with a message telling the admin to turn that on first (FR-062, scenario 8.5) in `plugins/discourse-community-links/lib/discourse_community_links/enabled_validator.rb`
- [X] T004 [P] Create locale files with setting descriptions, the validator message and the top-level `community_links` namespaces in `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml`
- [X] T005 Create `plugins/discourse-community-links/config/routes.rb` with three empty scopes — partner (`/community-links/...`), management (`/community-links/categories/...`, `/community-links/pairings/...`) and admin (`/admin/plugins/discourse-community-links/...`) — and mount the engine from `plugins/discourse-community-links/plugin.rb`
- [X] T006 [P] Add a spec for the settings and enable validator (defaults, bounds, refusal and message when category group moderation is off) in `plugins/discourse-community-links/spec/lib/enabled_validator_spec.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The link record, signed transport, connection vetting and the delivery record that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 [P] Migration creating `community_links_links` with columns, types, limits, nullability, defaults and unique indexes exactly as data-model.md defines `Link.public_id`, `Link.status`, `Link.role`, `Link.partner_site_id`, `Link.partner_base_url`, `Link.partner_title`, `Link.partner_logo_upload_id`, `Link.display_name`, `Link.handle`, `Link.upload_hosts`, `Link.secret_ciphertext`, `Link.previous_secret_ciphertext`, `Link.previous_secret_expires_at`, `Link.pairing_private_key_ciphertext`, `Link.partner_pairing_public_key`, `Link.manifest_refreshed_at`, `Link.last_delivery_out_at`, `Link.last_delivery_in_at`, `Link.created_by_id`, `Link.activated_at`, `Link.removed_at`, `Link.removed_by` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_links.rb`
- [X] T008 [P] Migration creating `community_links_host_approvals` exactly as data-model.md defines `HostApproval.link_id`, `HostApproval.host`, `HostApproval.status`, `HostApproval.resolved_addresses`, `HostApproval.allow_plain_http`, `HostApproval.approved_by_id`, `HostApproval.approved_at` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_host_approvals.rb`
- [X] T009 [P] Migration creating `community_links_deliveries` with the four indexes listed under data-model.md → Delivery → Indexes and columns exactly as data-model.md defines `Delivery.link_id`, `Delivery.bridge_id`, `Delivery.direction`, `Delivery.uid`, `Delivery.kind`, `Delivery.shared_topic_id`, `Delivery.sequence`, `Delivery.subject_type`, `Delivery.subject_id`, `Delivery.payload`, `Delivery.status`, `Delivery.refusal_reason`, `Delivery.attempts`, `Delivery.last_error`, `Delivery.backfill`, `Delivery.queued_at`, `Delivery.received_at`, `Delivery.completed_at`, `Delivery.next_attempt_at` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_deliveries.rb`
- [X] T010 [P] Implement reversible encryption of secrets at rest (`ActiveSupport::MessageEncryptor`, key from `Rails.application.key_generator` with a plugin-specific salt; unreadable ciphertext surfaces as "needs re-linking", never an exception that leaks data) per research R4 in `plugins/discourse-community-links/lib/discourse_community_links/protocol/secret_box.rb`
- [X] T011 Implement the `DiscourseCommunityLinks::Link` model: enums and validations per data-model.md for `Link.status`, `Link.role`, `Link.removed_by`, `Link.handle`, `Link.display_name`, `Link.partner_base_url`, `Link.partner_site_id`; the data-model.md Link **Rules** and **States** (no transition out of `removed`; cap counted over pending + active); secret/key accessors through `SecretBox` for `Link.secret_ciphertext`, `Link.previous_secret_ciphertext`, `Link.pairing_private_key_ciphertext`; secrets filtered from `inspect` and logs, in `plugins/discourse-community-links/app/models/discourse_community_links/link.rb`
- [X] T012 [P] Implement the `DiscourseCommunityLinks::HostApproval` model with the enum per data-model.md `HostApproval.status`, host normalisation per `HostApproval.host`, and the data-model.md HostApproval **Rules** (usable only while approved, link active and every resolved address within `HostApproval.resolved_addresses`; loopback, link-local and metadata addresses cannot be approved) in `plugins/discourse-community-links/app/models/discourse_community_links/host_approval.rb`
- [X] T013 [P] Implement the `DiscourseCommunityLinks::Delivery` model with enums per data-model.md `Delivery.direction`, `Delivery.status`, `Delivery.refusal_reason`, truncation of `Delivery.last_error` without payload content, and the **Outbound states** / **Inbound states** transitions from data-model.md in `plugins/discourse-community-links/app/models/discourse_community_links/delivery.rb`
- [X] T014 [P] Implement request and response signing (headers, canonical string, `v1=` HMAC-SHA256) per contracts/partner-protocol.md §1 in `plugins/discourse-community-links/lib/discourse_community_links/protocol/signer.rb`
- [X] T015 Implement signature verification per contracts/partner-protocol.md §1 and research R4: link looked up by public id and must be `active`; ±5 minute timestamp window; constant-time comparison against the current secret then an unexpired previous secret; one indistinguishable failure for every cause, in `plugins/discourse-community-links/lib/discourse_community_links/protocol/verifier.rb`
- [X] T016 Implement `Media::HostPolicy`, the single decision point for every outbound connection of this plugin, with the five ordered steps of research R11 (allowed-host list for the link; resolve once; refuse loopback/link-local/metadata/unspecified/`blocked_ip_blocks` always; public addresses pass; private addresses only with `community_links_allow_private_network_hosts` on **and** an approved `HostApproval` whose recorded addresses contain the resolved one; return the address to pin). It must not read or write the site-wide `allowed_internal_hosts` (FR-052–FR-054), in `plugins/discourse-community-links/lib/discourse_community_links/media/host_policy.rb`
- [X] T017 Implement the protocol HTTP client on `FinalDestination::HTTP`: HTTPS only with certificate and hostname verification, TLS/timeout options passed to `start`, `HostPolicy` consulted and the vetted address pinned before every connection, no automatic redirects, signs requests, and treats `bridge_gone`/`link_removed` answers as such only when their response signature verifies (FR-010, research R4) in `plugins/discourse-community-links/lib/discourse_community_links/protocol/client.rb`
- [X] T018 [P] Implement this site's stable site id (generated once, kept in `PluginStore`) in `plugins/discourse-community-links/lib/discourse_community_links/site_identity.rb`
- [X] T019 Implement the partner base controller: no session use; skips CSRF, XHR and login-required checks; `404` when `community_links_enabled` is off; `400` for an unknown `X-Community-Links-Version`; 1 MB body limit; per-link and per-IP `RateLimiter` answering `429` with `Retry-After`; authentication only through `Protocol::Verifier` with the uniform `401`; the error body and codes of contracts/partner-protocol.md §1; a helper for signed error responses, in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/base_controller.rb`
- [X] T020 [P] Create the Guardian extension with `can_administer_community_links?` (site admins only) per contracts/management-api.md → Guardian methods, and register it from `plugins/discourse-community-links/plugin.rb`, in `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb`
- [X] T021 [P] Implement a staff action log helper wrapping `StaffActionLogger#log_custom` for the `community_links_<action>` types of contracts/management-api.md §5, recording the acting user (including non-staff bridge managers) and never secrets or codes (FR-064, research R15) in `plugins/discourse-community-links/lib/discourse_community_links/staff_log.rb`
- [X] T022 [P] Add fabricators for link (pending/active/removed, with a usable secret), host approval and delivery in `plugins/discourse-community-links/spec/fabricators/community_links_fabricator.rb`
- [X] T023 Implement the in-process partner simulator used by all specs: signs and verifies with the real `Protocol::Signer`/`Verifier`, can play either side of the handshake and send any delivery kind, with outbound HTTP stubbed through WebMock (research R16) in `plugins/discourse-community-links/spec/support/partner_simulator.rb`
- [X] T024 [P] Spec for signer and verifier (valid signature; unknown/pending/removed link; stale timestamp; wrong secret; previous secret before and after expiry; identical failure for every cause) in `plugins/discourse-community-links/spec/lib/protocol/verifier_spec.rb`
- [X] T025 [P] Spec for `SecretBox` and the `Link` model (round trip; secrets absent from `inspect`; link cap; state transitions; `https`-only `Link.partner_base_url` per data-model.md) in `plugins/discourse-community-links/spec/models/link_spec.rb`
- [X] T026 [P] Spec for `Media::HostPolicy` covering each of the five R11 steps, including: host not on the link's list; private address without approval; approved host whose address later changes; operator switch off; loopback, link-local and metadata addresses refused even when approved; approval for one link not usable by another (SC-009) in `plugins/discourse-community-links/spec/lib/media/host_policy_spec.rb`
- [X] T027 [P] Spec for the protocol client (plain HTTP refused; certificate failure refused; policy consulted before connecting; address pinned; unsigned `bridge_gone`/`link_removed` treated as an ordinary failure) in `plugins/discourse-community-links/spec/lib/protocol/client_spec.rb`
- [X] T028 [P] Request spec for the partner base controller behaviour through a throwaway signed route (404 when disabled; uniform 401; version 400; body limit; 429 with `Retry-After`) in `plugins/discourse-community-links/spec/requests/partner/authentication_spec.rb`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Link two sites (Priority: P1) 🎯 MVP

**Goal**: An admin invites a partner by address and gets a one-time code; the partner's admin pastes it, sees the inviter's title, logo and address, confirms, and both sites show an active link whose secret nobody ever sees.

**Independent Test**: With the partner simulator (or two HTTPS dev sites per quickstart.md → Story 1), create an invitation, accept it, and verify both sides list the link as active with the right title and address — and that a reused, expired, wrong or wrong-address code never produces a link.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T029 [P] [US1] Request spec for contracts/partner-protocol.md §2 (manifest: public, cacheable, hostnames only, nothing non-public, 404 when disabled) in `plugins/discourse-community-links/spec/requests/partner/manifest_spec.rb`
- [X] T030 [P] [US1] Request spec for contracts/partner-protocol.md §3.1 and §3.2 with every row of the result tables: success; unknown/used/expired/void code and wrong MAC giving one indistinguishable `403`; `base_url` different from the invited address refused (scenario 1.5); link cap `409`; throttling `429`; invitation void after 5 failures; inviter activates only on a valid key confirmation; acceptor accepts a confirm only for an admin-confirmed pending acceptance, in `plugins/discourse-community-links/spec/requests/partner/handshake_spec.rb`
- [X] T031 [P] [US1] Request spec for contracts/management-api.md §1 link endpoints (list, invitation, preview, acceptance, show, update): admin-only (moderators and bridge managers get `403`, scenario 1.7); code returned exactly once; preview stores nothing active; no secret, key, token or pairing tag in any response; each distinguishable failure case, in `plugins/discourse-community-links/spec/requests/admin/links_spec.rb`
- [X] T032 [P] [US1] Service specs for `Link::Invite`, `Link::PreviewAcceptance`, `Link::Accept`, `Link::CompleteHandshake`, `Link::ConfirmHandshake` and `Link::RefreshManifest` in `plugins/discourse-community-links/spec/services/link/` (one file per service)
- [X] T033 [P] [US1] Spec for the link code (round trip; token never stored; tampered or malformed code rejected) in `plugins/discourse-community-links/spec/lib/protocol/link_code_spec.rb`
- [X] T034 [P] [US1] System spec with page objects for inviting (code shown once in a modal, pending link listed) and accepting (preview of title, logo, address; confirm; active link; clear failure on reuse) in `plugins/discourse-community-links/spec/system/admin_links_spec.rb` and `plugins/discourse-community-links/spec/system/page_objects/pages/admin_community_links.rb`

### Implementation for User Story 1

- [X] T035 [P] [US1] Migration creating `community_links_link_invitations` exactly as data-model.md defines `LinkInvitation.link_id`, `LinkInvitation.public_id`, `LinkInvitation.mac_key_ciphertext`, `LinkInvitation.expires_at`, `LinkInvitation.consumed_at`, `LinkInvitation.failed_attempts` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_link_invitations.rb`
- [X] T036 [US1] Implement the `DiscourseCommunityLinks::LinkInvitation` model: usable only when unexpired per data-model.md `LinkInvitation.expires_at`, unconsumed per `LinkInvitation.consumed_at` (set atomically), and below the void threshold of `LinkInvitation.failed_attempts`; MAC key stored through `SecretBox` per `LinkInvitation.mac_key_ciphertext`; add an invitation fabricator to `plugins/discourse-community-links/spec/fabricators/community_links_fabricator.rb`, in `plugins/discourse-community-links/app/models/discourse_community_links/link_invitation.rb`
- [X] T037 [P] [US1] Implement the link code (encode/decode, 32-byte token, HKDF-SHA256 derivation of the handshake MAC key, canonical body MAC) per research R3 in `plugins/discourse-community-links/lib/discourse_community_links/protocol/link_code.rb`
- [X] T038 [P] [US1] Implement the public manifest endpoint per contracts/partner-protocol.md §2 (site id, title, base URL, logo URL, upload hostnames; 5-minute cache) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/manifest_controller.rb` and route it in `plugins/discourse-community-links/config/routes.rb`
- [X] T039 [US1] Implement `Link::Invite` (admin policy; contract with length limits from data-model.md `Link.display_name` and `Link.partner_base_url`; link cap FR-005; derives a unique `Link.handle` per data-model.md; creates the pending link and invitation; returns the code once; logs `link_invited`) in `plugins/discourse-community-links/app/services/discourse_community_links/link/invite.rb`
- [X] T040 [US1] Implement `Link::PreviewAcceptance` (admin policy; decodes the code; reads the inviter's manifest through `Protocol::Client`; requires the manifest `base_url` to equal the code's; returns title, logo URL, address and whether the host needs a private-network approval or is blocked by the operator switch; stores nothing as active — FR-002) in `plugins/discourse-community-links/app/services/discourse_community_links/link/preview_acceptance.rb`
- [X] T041 [US1] Implement `Link::Accept` (admin policy; requires `confirmed: true`; link cap; stores a pending acceptor link; sends the §3.1 request MAC'd with the token-derived key; logs `link_accepted`) in `plugins/discourse-community-links/app/services/discourse_community_links/link/accept.rb`
- [X] T042 [US1] Implement `Link::CompleteHandshake` for the inviter side of contracts/partner-protocol.md §3: verify MAC, expiry, unused and non-void state and that the claimed `base_url` equals the invited address (normalised scheme + host + port + path prefix); count failed attempts; generate the 32-byte secret and this link's RSA-3072 pairing key pair; deliver them by calling **back** to the invited address at `/community-links/handshake/confirm` through `Protocol::Client`; activate the link and consume the invitation only on a valid key confirmation, otherwise discard the secret (FR-003, FR-004, research R3) in `plugins/discourse-community-links/app/services/discourse_community_links/link/complete_handshake.rb`, run after the `202` by `plugins/discourse-community-links/app/jobs/regular/community_links/complete_handshake.rb`
- [X] T043 [US1] Implement `Link::ConfirmHandshake` for the acceptor side of contracts/partner-protocol.md §3.2: match an admin-confirmed pending acceptance, verify the MAC and nonce, store the secret and partner pairing public key encrypted, generate this side's pairing key pair, answer with the key-confirmation MAC, and mark the link active, in `plugins/discourse-community-links/app/services/discourse_community_links/link/confirm_handshake.rb`
- [X] T044 [US1] Implement the handshake controller (both unsigned, MAC'd endpoints; `RateLimiter` per IP and per invitation; the status codes of contracts/partner-protocol.md §3.1) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/handshake_controller.rb` and route it in `plugins/discourse-community-links/config/routes.rb`
- [X] T045 [US1] Implement `Link::RefreshManifest` (re-read an active partner's manifest; refuse a changed `base_url` or site id; update `Link.partner_title`, `Link.upload_hosts`, `Link.manifest_refreshed_at` per data-model.md; record any newly listed host that resolves to a private address as a `pending` `HostApproval` and never use it until approved — FR-009, FR-053, scenario 6.5) in `plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_manifest.rb`
- [X] T046 [P] [US1] Implement the daily manifest refresh job over active links in `plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_manifests.rb`
- [X] T047 [P] [US1] Implement the job that sets pending links with expired invitations to `removed` (data-model.md → Retention and cleanup) in `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire_invitations.rb`
- [X] T048 [P] [US1] Implement the link serializers (list and detail fields of contracts/management-api.md §1; never a secret, key, token or pairing tag) in `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/link_detail_serializer.rb`
- [X] T049 [US1] Implement the admin links controller actions `index`, `show`, `update` (display name; `Link.handle` editable only while no remote author exists, per data-model.md), `invitations#create`, `acceptances#preview`, `acceptances#create` as thin calls to the services with the response codes of contracts/management-api.md §1, and add the routes, in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `plugins/discourse-community-links/config/routes.rb`
- [X] T050 [US1] Register the admin plugin area with tabs *Links*, *Bridges*, *Settings* (research R13) in `plugins/discourse-community-links/plugin.rb` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/admin-community-links-route-map.js`, with the links index route and template under `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/`
- [X] T051 [P] [US1] Implement the links list component (`d-table`, status, partner title and address, bridges count, last delivery each way, empty state — FR-006) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-list.gjs`
- [X] T052 [P] [US1] Implement the invite form (FormKit; address and display name) and the one-time code modal in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-invite-form.gjs` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/modal/community-links-code.gjs`
- [X] T053 [P] [US1] Implement the accept form (FormKit; paste code → preview with escaped title, logo and address → explicit confirm; distinct messages for the failure cases of contracts/management-api.md §1) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-accept-form.gjs`
- [X] T054 [US1] Implement the link detail page with the *Overview* tab (status, display name and handle editing) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-overview.gjs` and its route/template under `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/`
- [X] T055 [P] [US1] QUnit component tests for the links list, invite form and accept form in `plugins/discourse-community-links/test/javascripts/components/community-links-admin-test.gjs`

**Checkpoint**: Two sites can be linked and the link is visible to admins on both

---

## Phase 4: User Story 2 - Bridge a category (Priority: P1)

**Goal**: A bridge manager proposes a bridge from a category they moderate to a category the partner offers, choosing a direction; the partner-side bridge manager accepts; the bridge is active only when both sides have accepted.

**Independent Test**: With an active link, propose a bridge on one side, accept on the other (simulator), and verify it is active on both with the chosen direction; that a one-sided proposal stays inactive; that non-managers are denied; and that restricted categories require the audience confirmation.

### Tests for User Story 2 ⚠️

- [X] T056 [P] [US2] Request spec for contracts/partner-protocol.md §4.1, §4.2 and the `accept`/`decline` events of `POST /community-links/bridges/:bridge_id/:event`: unsigned caller `401`; list holds only all-member-readable categories plus restricted ones offered to *this* link; proposal to a non-offered category `422 not_offered`; stored direction is the mirror image; bridge of another link `404 bridge_gone` (signed) in `plugins/discourse-community-links/spec/requests/partner/bridges_spec.rb`
- [X] T057 [P] [US2] Request spec for contracts/management-api.md §2 (`GET bridges`, offered categories, propose, accept, decline, `PUT offered`): `404` for a category the user cannot see; `403` for non-managers (scenario 2.6); response exposes nothing else about the category (FR-014, scenario 2.7); `422` without `audience_confirmed` when either side is restricted (FR-015); one non-removed bridge per (link, category); link must be active, in `plugins/discourse-community-links/spec/requests/category_bridges_spec.rb`
- [X] T058 [P] [US2] Guardian spec for `can_manage_community_bridge?`: admins; members of the category's moderation groups; false when `enable_category_group_moderation` is off; false for ordinary moderators of other categories, in `plugins/discourse-community-links/spec/lib/guardian_extension_spec.rb`
- [X] T059 [P] [US2] Service specs for `Bridge::Propose`, `Bridge::Accept`, `Bridge::Decline`, `Bridge::Activate` and `Bridge::OfferCategory` in `plugins/discourse-community-links/spec/services/bridge/` (one file per service)
- [X] T060 [P] [US2] System spec with page objects for a non-admin bridge manager: Community links entry on the category page, choosing link, partner category and direction, audience confirmation for a restricted category, accepting an incoming proposal, in `plugins/discourse-community-links/spec/system/category_bridges_spec.rb` and `plugins/discourse-community-links/spec/system/page_objects/pages/category_community_links.rb`

### Implementation for User Story 2

- [X] T061 [P] [US2] Migration creating `community_links_bridges` with the unique partial index under data-model.md → Bridge → Indexes and columns exactly as data-model.md defines `Bridge.public_id`, `Bridge.link_id`, `Bridge.category_id`, `Bridge.remote_category_id`, `Bridge.remote_category_name`, `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_site`, `Bridge.local_accepted_by_id`, `Bridge.local_accepted_at`, `Bridge.remote_accepted_at`, `Bridge.local_audience_confirmed`, `Bridge.remote_restricted`, `Bridge.remote_audience`, `Bridge.paused_by`, `Bridge.paused_at`, `Bridge.removed_at`, `Bridge.partner_moderators_group_id`, `Bridge.moderators_snapshot_at`, `Bridge.backfill_completed_at` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_bridges.rb`
- [X] T062 [P] [US2] Migration creating `community_links_offered_categories` exactly as data-model.md defines `OfferedCategory.link_id`, `OfferedCategory.category_id`, `OfferedCategory.offered_by_id` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_offered_categories.rb`
- [X] T063 [US2] Implement the `DiscourseCommunityLinks::Bridge` model: enums per data-model.md `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_site`, `Bridge.paused_by`; the data-model.md Bridge **States** and **Direction check** (`sends?`, `receives?`); `effectively_active?` false whenever the link is not active; active only when both `Bridge.local_accepted_at` and `Bridge.remote_accepted_at` are set; add a fabricator to `plugins/discourse-community-links/spec/fabricators/community_links_fabricator.rb`, in `plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb`
- [X] T064 [P] [US2] Implement the `DiscourseCommunityLinks::OfferedCategory` model per data-model.md (`OfferedCategory.category_id` unique with `OfferedCategory.link_id`) plus a query returning the categories offered to a link: every category that is not read-restricted, plus restricted ones with a row for that link (FR-013), in `plugins/discourse-community-links/app/models/discourse_community_links/offered_category.rb`
- [X] T065 [US2] Add `can_manage_community_bridge?(category)` per contracts/management-api.md → Guardian methods (admins; members of the category's moderation groups, excluding any group referenced by a `Bridge.partner_moderators_group_id`; only when `enable_category_group_moderation` is on) to `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb`
- [X] T066 [P] [US2] Implement `Outbound::Coverage`: a category's audience ("everyone" or its reader group-id set) and the `A ⊇ B` comparison of research R7, plus "is restricted" and reader group names for display (FR-015, FR-016) in `plugins/discourse-community-links/lib/discourse_community_links/outbound/coverage.rb`
- [X] T067 [US2] Implement `Bridge::Propose` (policy `can_manage_community_bridge?`; link active; target in the partner's offered list fetched server-side; `audience_confirmed` required when either side is restricted; generates `Bridge.public_id`; proposing counts as the proposer's acceptance; sends the §4.2 call; logs `bridge_proposed`) in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/propose.rb`
- [X] T068 [US2] Implement `Bridge::Accept` and `Bridge::Decline` for both the local manager action and the partner's signed event (bridge must belong to the category / to the calling link; audience confirmation rule; calls `Bridge::Activate` when both acceptances are present; logs `bridge_accepted`) in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/accept.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/decline.rb`
- [X] T069 [US2] Implement `Bridge::Activate` (sets the bridge active only when both sides accepted and the link is active — FR-012; later stories extend it with backfill and the partner-moderators group) in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/activate.rb`
- [X] T070 [P] [US2] Implement `Bridge::OfferCategory` (bridge manager opts a restricted category in or out of one link's offered list; logs `restricted_category_offered`) in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/offer_category.rb`
- [X] T071 [US2] Implement the signed partner endpoints `GET /community-links/categories` (§4.1), `POST /community-links/bridges` (§4.2; store the incoming proposal as `proposed` with mirrored direction, `Bridge.remote_restricted` and `Bridge.remote_audience`) and the `accept`/`decline` events in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/categories_controller.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/bridges_controller.rb`, with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T072 [P] [US2] Implement the bridge serializers for bridge managers (bridge fields, incoming proposals, selectable active links, whether the category is restricted and its audience names — and no other category attribute, FR-014) in `plugins/discourse-community-links/app/serializers/discourse_community_links/category_bridges_serializer.rb`
- [X] T073 [US2] Implement the bridge-manager controller actions `index`, `offered_categories`, `create`, `accept`, `decline`, `offered` per contracts/management-api.md §2 (category loaded and `can_manage_community_bridge?` checked first; `404` when the category is not visible) in `plugins/discourse-community-links/app/controllers/discourse_community_links/category_bridges_controller.rb`, with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T074 [P] [US2] Implement the admin bridges list endpoint (`GET bridges.json`, all bridges on the site — FR-019) in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/bridges_controller.rb` and its list component in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-bridges-list.gjs`
- [X] T075 [US2] Add `can_manage_any_community_bridge` to the current-user serializer (contracts/management-api.md §4) in `plugins/discourse-community-links/plugin.rb`, updating the typed current-user `Fields` interface and its type test if that model is typed
- [X] T076 [US2] Add the bridge-manager route `/c/:slug/:id/community-links` (separate from category settings, research R13) in `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/category-community-links.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/category-community-links.gjs`
- [X] T077 [P] [US2] Implement the bridge list component (bridges, incoming proposals with accept/decline, status and direction) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-bridge-list.gjs`
- [X] T078 [P] [US2] Implement the proposal form (FormKit: link, partner category by name, direction defaulting to two-way) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-bridge-proposal-form.gjs`
- [X] T079 [P] [US2] Implement the audience confirmation component showing who can read on each side and requiring an explicit confirmation, plus the offer-this-category control for restricted categories (FR-013, FR-015) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-audience-confirmation.gjs`
- [X] T080 [P] [US2] Add the category page entry shown only to users who may manage a bridge for that category (`category-navigation` outlet) in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/category-navigation/community-links-entry.gjs` and styles in `plugins/discourse-community-links/assets/stylesheets/community-links.scss`
- [X] T081 [P] [US2] QUnit component tests for the bridge list, proposal form and audience confirmation in `plugins/discourse-community-links/test/javascripts/components/community-links-bridges-test.gjs`

**Checkpoint**: A category can be bridged by consent of both sides; nothing is mirrored yet

---

## Phase 5: User Story 3 - One conversation in two places (Priority: P1)

**Goal**: New topics, replies and edits in a bridged category appear on the partner within seconds, attributed to their authors with a partner badge, cooked locally, in order, exactly once — and a delivery can touch only topics shared on the bridge it arrives on.

**Independent Test**: On an active two-way bridge (simulator as the partner), create a topic locally and verify the outbound deliveries; send a reply and an edit from the partner and verify they land in the same topic, in order, under a shadow account; verify whispers, small actions and hidden posts are never sent and that a delivery naming a never-shared topic is refused.

### Tests for User Story 3 ⚠️

- [X] T082 [P] [US3] Request spec for contracts/partner-protocol.md §5.1 asserting each of the nine checks, in order, with its status and code, plus `202` on success and `200 duplicate` applying nothing (FR-024, FR-025) in `plugins/discourse-community-links/spec/requests/partner/deliveries_spec.rb`
- [X] T083 [P] [US3] Spec for `Outbound::Eligibility` and `Outbound::Coverage`: whisper, small action, hidden, deleted, user-deleted, personal message, suspended shared topic, paused/removed bridge, closed direction; sibling category with equal-or-wider audience covered; narrower audience and restricted subcategory not covered (FR-016, FR-023, FR-031) in `plugins/discourse-community-links/spec/lib/outbound/eligibility_spec.rb`
- [X] T084 [P] [US3] Spec for `Outbound::PayloadBuilder` asserting each kind carries exactly the fields of contracts/partner-protocol.md §5.2/§5.3 and never `cooked`, email, IP, custom fields or flagger identity in `plugins/discourse-community-links/spec/lib/outbound/payload_builder_spec.rb`
- [X] T085 [P] [US3] Service specs for `Inbound::ReceiveDelivery`, `Inbound::ApplyTopic` and `Inbound::ApplyPost` (creation, reply position, edits to title/body/tags/category path, later-queued edit wins with both in history, subcategory creation and nesting limit, mention rewriting, backfill keeps timestamps and notifies nobody) in `plugins/discourse-community-links/spec/services/inbound/` (one file per service)
- [X] T086 [P] [US3] Job specs for `SendDelivery` (send-time re-check → `cancelled`; per-topic order; retry schedule; `failed` after 7 days; `429` not counted as an attempt), `ApplyDelivery` (sequence order; waiting 10 × 30 s then `failed`), `BackfillBridge` and `PruneDeliveries` in `plugins/discourse-community-links/spec/jobs/regular/community_links/` and `plugins/discourse-community-links/spec/jobs/scheduled/community_links/`
- [X] T087 [P] [US3] Security regression #3 of quickstart.md: a signed delivery naming a local topic never sent on that bridge (other category, private category, personal message, topic on another bridge) is `not_shared` and creates no post, revision or shared-topic row (SC-005) in `plugins/discourse-community-links/spec/security/unshared_topic_spec.rb`
- [X] T088 [P] [US3] Security regressions #4 and #5 of quickstart.md: topic moved to a staff-only category sends `topic.unshared`, later replies are never sent, moving back resumes; topics of a restricted subcategory under a public bridged category are never sent, in `plugins/discourse-community-links/spec/security/coverage_spec.rb`
- [X] T089 [P] [US3] Security regression: HTML in `raw` is cooked and sanitised locally, a `cooked` field in a delivery is ignored, unknown fields are dropped; the posting-rule exemption of FR-028 applies to a delivery on an active bridge and to nothing else (scenario 3.6); a mention never notifies an unrelated same-named local user and group/`@here`/`@all` mentions notify nobody (FR-034), in `plugins/discourse-community-links/spec/security/mirrored_content_spec.rb`
- [X] T090 [P] [US3] Spec for echo suppression and one-bridge-per-topic: a change applied from the partner enqueues nothing; a topic covered by a second bridge stays on the first (FR-020, FR-032) in `plugins/discourse-community-links/spec/lib/outbound/enqueuer_spec.rb`

### Implementation for User Story 3

- [X] T091 [P] [US3] Migration creating `community_links_shared_topics` with the unique index under data-model.md → SharedTopic → Indexes and columns exactly as data-model.md defines `SharedTopic.bridge_id`, `SharedTopic.topic_id`, `SharedTopic.origin`, `SharedTopic.remote_topic_id`, `SharedTopic.state`, `SharedTopic.next_sequence`, `SharedTopic.last_applied_sequence`, `SharedTopic.state_digest`, `SharedTopic.ended_at` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_shared_topics.rb`
- [X] T092 [P] [US3] Migration creating `community_links_shared_posts` exactly as data-model.md defines `SharedPost.shared_topic_id`, `SharedPost.post_id`, `SharedPost.remote_post_id`, `SharedPost.origin`, `SharedPost.remote_author_id`, `SharedPost.content_queued_at`, `SharedPost.content_site`, `SharedPost.state_digest`, `SharedPost.media_pending` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_shared_posts.rb`
- [X] T093 [P] [US3] Migration creating `community_links_category_maps` exactly as data-model.md defines `CategoryMap.bridge_id`, `CategoryMap.remote_category_id`, `CategoryMap.category_id` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_category_maps.rb`
- [X] T094 [P] [US3] Migration creating `community_links_remote_authors` exactly as data-model.md defines `RemoteAuthor.link_id`, `RemoteAuthor.remote_user_id`, `RemoteAuthor.remote_username`, `RemoteAuthor.remote_name`, `RemoteAuthor.shadow_user_id`, `RemoteAuthor.pairing_tag`, `RemoteAuthor.avatar_sha256`, `RemoteAuthor.reports_moderator` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_remote_authors.rb`
- [X] T095 [US3] Implement the `DiscourseCommunityLinks::SharedTopic` model: enums per data-model.md `SharedTopic.origin` and `SharedTopic.state`; the data-model.md **States**; atomic allocation from `SharedTopic.next_sequence`; the two resolvers of research R6, always scoped by bridge (`for_sender_origin(bridge, remote_topic_id)`, `for_receiver_origin(bridge, topic_id)` requiring local origin); rows created only through the two data-model.md **Creation paths**, in `plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb`
- [X] T096 [P] [US3] Implement the `DiscourseCommunityLinks::SharedPost` model (enums per data-model.md `SharedPost.origin` and `SharedPost.content_site`; resolver by `SharedPost.remote_post_id` under a shared topic; digest per `SharedPost.state_digest`) and the `DiscourseCommunityLinks::CategoryMap` model (per data-model.md `CategoryMap.remote_category_id` unique with `CategoryMap.bridge_id`) in `plugins/discourse-community-links/app/models/discourse_community_links/shared_post.rb` and `plugins/discourse-community-links/app/models/discourse_community_links/category_map.rb`
- [X] T097 [P] [US3] Implement the `DiscourseCommunityLinks::RemoteAuthor` model (uniqueness per data-model.md `RemoteAuthor.remote_user_id` with `RemoteAuthor.link_id` and `RemoteAuthor.shadow_user_id`; username character validation per `RemoteAuthor.remote_username`; `shadow?(user)` lookup as the sole authority for "is a shadow account") and add fabricators for shared topic, shared post and remote author to `plugins/discourse-community-links/spec/fabricators/community_links_fabricator.rb`, in `plugins/discourse-community-links/app/models/discourse_community_links/remote_author.rb`
- [X] T098 [P] [US3] Implement `DiscourseCommunityLinks.applying_inbound { }` (thread-local flag read by every outbound event handler — FR-032, research R5) in `plugins/discourse-community-links/lib/discourse_community_links/inbound_context.rb`
- [X] T099 [P] [US3] Implement `Outbound::Eligibility`, the only gate for what may leave, evaluated at send time with the post rules of research R7 (FR-023) in `plugins/discourse-community-links/lib/discourse_community_links/outbound/eligibility.rb`
- [X] T100 [US3] Extend `Outbound::Coverage` with topic coverage for a bridge (bridged category or descendant, or any category whose audience contains the bridged category's — research R7, FR-016, scenario 3.9) in `plugins/discourse-community-links/lib/discourse_community_links/outbound/coverage.rb`
- [X] T101 [P] [US3] Implement `Outbound::MentionMapper`: build the `mentions` map on the way out and, on the way in, rewrite each user mention to the same person's local username and neutralise everything unresolved and every group/`@here`/`@all` mention (FR-034, research R8) in `plugins/discourse-community-links/lib/discourse_community_links/outbound/mention_mapper.rb`
- [X] T102 [US3] Implement `Outbound::PayloadBuilder`, the only producer of wire payloads, for `topic.created`, `topic.updated`, `topic.unshared`, `topic.reshared`, `post.created`, `post.edited` with whitelisted fields from current database state (contracts/partner-protocol.md §5.2–§5.3; research R7; author and actor references without email; `uploads` left empty until User Story 6) in `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb`
- [X] T103 [US3] Implement `Outbound::Enqueuer`: skip while applying inbound; find or create the shared topic only for a covered topic on a sending bridge and never when the topic already has one (FR-020); write an outbound `Delivery` with the next sequence and only references per data-model.md `Delivery.subject_type`, `Delivery.subject_id`, `Delivery.payload`; drop a change whose resulting state equals the stored digest; enqueue `SendDelivery`, in `plugins/discourse-community-links/lib/discourse_community_links/outbound/enqueuer.rb`
- [X] T104 [US3] Wire after-commit handlers for `topic_created`, `post_created`, `post_edited` (title, body, tags), `topic_category_changed`, conversion to a personal message, and changes to `read_restricted`/`category_groups` of a category holding shared topics — re-evaluating coverage, setting `suspended_local`/`active` and sending `topic.unshared`/`topic.reshared` (FR-022, FR-031) in `plugins/discourse-community-links/plugin.rb`
- [X] T105 [US3] Implement `Jobs::CommunityLinks::SendDelivery`: per-shared-topic `DistributedMutex` and lowest-unsent-sequence-first; re-check link, bridge, direction, shared-topic state and eligibility, marking `cancelled` when no longer eligible; build, sign and post; retry schedule of research R5 until 7 days after `Delivery.queued_at` then `failed`; honour `429`/`Retry-After` without counting an attempt; update `Link.last_delivery_out_at`, in `plugins/discourse-community-links/app/jobs/regular/community_links/send_delivery.rb`
- [X] T106 [US3] Implement `Inbound::ReceiveDelivery`: contract validating the envelope and per-kind `data` with the limits of contracts/partner-protocol.md §5.3 and dropping unknown fields; checks 2–9 of §5.1 in order; topic resolved only through `SharedTopic` resolvers for the delivery's own bridge; insert the inbound row (unique `Delivery.uid` per link and direction); enqueue `ApplyDelivery`; record refusals with `Delivery.refusal_reason`, in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/receive_delivery.rb`
- [X] T107 [US3] Implement the deliveries endpoint (`POST /community-links/deliveries`; statuses of §5.1; per-link `RateLimiter` sized for 20/s sustained with `429` + `Retry-After`, recording throttling for the activity page — SC-007) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/deliveries_controller.rb`, with the route in `plugins/discourse-community-links/config/routes.rb`
- [X] T108 [US3] Implement `RemoteAuthor::Provision`: find or create exactly one remote author per link and remote user; create the shadow user modelled on `User::CreateBot` (active, approved, not staged, trust level 0, no password, random `@community-links.invalid` placeholder address, "never" email preferences); username `<partner-username>.<handle>` through `UserNameSuggester`; name from the partner display name; no partner-supplied address stored (FR-035, research R9) in `plugins/discourse-community-links/app/services/discourse_community_links/remote_author/provision.rb`
- [X] T109 [US3] Implement `ShadowAccountGuard` and register it: for users that are a `RemoteAuthor.shadow_user_id`, refuse changing or adding emails, setting a password, `admin`/`moderator`/`staged` flags, API keys and user API keys, associated accounts, security keys/passkeys, email tokens, impersonation and invite redemption; drop all email with `register_email_notification_filter`; reserve usernames ending in `.<handle>` of any link (FR-036, research R9) in `plugins/discourse-community-links/lib/discourse_community_links/shadow_account_guard.rb` and `plugins/discourse-community-links/plugin.rb`
- [X] T110 [US3] Implement `Inbound::ApplyTopic` for `topic.created` (new local topic in the bridged category tree, creating the `remote`-origin shared topic row), `topic.updated`, `topic.unshared` and `topic.reshared`; find or create matching subcategories with the bridged category's permissions within `max_category_nesting`, recording `CategoryMap` rows (FR-017, research R12); tags created only if the actor's local identity may, in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_topic.rb`
- [X] T111 [US3] Implement `Inbound::ApplyPost` for `post.created` and `post.edited`, the **only** place that passes `skip_validations`/`skip_guardian`/no rate limits to `PostCreator` and only after R6 resolution succeeded (FR-028); `raw` only, cooked locally (FR-030); mentions rewritten through `MentionMapper`; reply parent resolved through `SharedPost`; edits through `PostRevisor` as the actor's local identity with guardian checks on (the origin author may always edit their own mirrored post) and an edit reason saying it arrived through the bridge; simultaneous-edit rule using `SharedPost.content_queued_at` and `SharedPost.content_site` per data-model.md with `queued_at` clamped to receipt time; backfill keeps origin timestamps and creates no notifications (research R8) in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_post.rb`
- [X] T112 [US3] Make mirrored posts ordinary member content whatever the author account's role: member-level cook and alert options for posts with a `SharedPost` row (FR-042, research R8 "to verify"). Use an existing plugin hook; only if none exists, add a generic mechanism-named modifier in core with its own core spec (never under the JSON:API Kit paths), in `plugins/discourse-community-links/plugin.rb`
- [X] T113 [US3] Implement `Jobs::CommunityLinks::ApplyDelivery`: per-topic mutex; enforce `SharedTopic.last_applied_sequence`; re-check link and bridge state; dispatch by kind inside `applying_inbound`; re-enqueue out-of-order or missing-parent deliveries 30 s later up to 10 times then `failed`; cap concurrent applies per link; update digests, sequence and `Link.last_delivery_in_at`, in `plugins/discourse-community-links/app/jobs/regular/community_links/apply_delivery.rb`
- [X] T114 [P] [US3] Implement `Jobs::CommunityLinks::ReconcileTopic` (after `topic.reshared`, enqueue through the normal outbound path whatever is eligible now) in `plugins/discourse-community-links/app/jobs/regular/community_links/reconcile_topic.rb`
- [X] T115 [US3] Implement `Jobs::CommunityLinks::BackfillBridge` (newest `community_links_backfill_topics` covered topics, oldest first, through the normal outbound path with `Delivery.backfill` set; 0 disables; sets `Bridge.backfill_completed_at`) in `plugins/discourse-community-links/app/jobs/regular/community_links/backfill_bridge.rb`, and enqueue it for a sending bridge from `plugins/discourse-community-links/app/services/discourse_community_links/bridge/activate.rb` (FR-021)
- [X] T116 [P] [US3] Implement the scheduled prune of delivery rows older than 30 days (the replay horizon of FR-025; batched) in `plugins/discourse-community-links/app/jobs/scheduled/community_links/prune_deliveries.rb`
- [X] T117 [US3] Add `community_link` (`partner_title`, `kind`) to the post serializer for mirrored posts only (contracts/management-api.md §4, FR-041), preloaded to avoid N+1 in the post stream, in `plugins/discourse-community-links/plugin.rb`, updating the typed post `Fields` interface and type test in the same change if that model is typed
- [X] T118 [P] [US3] Implement the "from/via <partner>" post badge beside the poster name (`post-meta-data-poster-name` outlet; template-only) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-post-badge.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/post-meta-data-poster-name/community-links-post-badge.gjs`, with a QUnit test in `plugins/discourse-community-links/test/javascripts/components/community-links-post-badge-test.gjs`

**Checkpoint**: MVP — Stories 1–3 work end to end with remote authors; text conversations mirror both ways inside the agreed boundaries

---

## Phase 6: User Story 4 - Remote authors and people active on both sites (Priority: P2)

**Goal**: Remote authors are clearly marked and cannot be taken over; a person with accounts on both sites is invited to confirm the pairing once, after which their mirrored posts on that link belong to their local account — without any email address or email-derived value leaving either site.

**Independent Test**: Mirror a post from a partner-only author and verify the shadow account's name, card note and inability to sign in. Then, for a matching verified email, verify the post stays under the shadow account with a pending invitation, and that only the owner's confirmation in a browser session re-attributes past and future posts.

### Tests for User Story 4 ⚠️

- [X] T119 [P] [US4] Spec for `RemoteAuthor::Provision` and `ShadowAccountGuard`: same author reuses one account; username clash and over-length variants; no stored real address; every credential route of FR-036 refused (email, password, API key, associated account, passkey, email token, impersonation, invite redemption, registration with a `.<handle>` look-alike) in `plugins/discourse-community-links/spec/security/shadow_account_spec.rb`
- [X] T120 [P] [US4] Spec for `Pairing::BlindEvaluator` against the RFC 9474 deterministic-variant test vectors, plus: blinded input reveals nothing reusable, tags differ per link key, malformed input rejected, in `plugins/discourse-community-links/spec/lib/pairing/blind_evaluator_spec.rb`
- [X] T121 [P] [US4] Service specs for `Pairing::Detect`, `Pairing::Confirm`, `Pairing::Decline` and `Pairing::Remove` (invite once per remote author; declined/removed never re-invited; one confirmed pairing per user per link; re-attribution of existing posts; later posts back to shadow after removal) in `plugins/discourse-community-links/spec/services/pairing/` (one file per service)
- [X] T122 [P] [US4] Request specs for contracts/management-api.md §3 and `DELETE pairings/:id` in §1 (confirm refused for API-key requests and for an admin acting on another user; owner or admin may remove) and for contracts/partner-protocol.md §4.3 (500-element limit, daily budget, signed only) in `plugins/discourse-community-links/spec/requests/pairings_spec.rb` and `plugins/discourse-community-links/spec/requests/partner/pairing_spec.rb`
- [X] T123 [P] [US4] Security regression #1 of quickstart.md: an author whose pairing tag matches a local admin stays under the shadow account with a pending invitation until that admin confirms in a browser session; a paired staff account's mirrored post is ordinary member content (FR-042); a suspended or silenced shadow/paired author is refused `author_restricted` (FR-043), in `plugins/discourse-community-links/spec/security/pairing_attribution_spec.rb`
- [X] T124 [P] [US4] Security regression #2 of quickstart.md: capture every outbound request and payload produced through the partner simulator and assert none contains an email address or a deterministic function of one the receiver could compute alone, and that nothing is sent to the partner on detection, confirmation or decline (FR-040, SC-008) in `plugins/discourse-community-links/spec/security/email_disclosure_spec.rb`
- [X] T125 [P] [US4] System spec for the member: notification on detection, preferences page showing partner username, name, profile link and sample post, confirm and decline, and the user card note on a shadow account, in `plugins/discourse-community-links/spec/system/pairing_spec.rb`

### Implementation for User Story 4

- [X] T126 [P] [US4] Migration creating `community_links_pairing_tags` exactly as data-model.md defines `PairingTag.link_id`, `PairingTag.user_id`, `PairingTag.tag`, `PairingTag.email_digest` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_pairing_tags.rb`
- [X] T127 [P] [US4] Migration creating `community_links_pairings` exactly as data-model.md defines `Pairing.remote_author_id`, `Pairing.user_id`, `Pairing.status`, `Pairing.invited_at`, `Pairing.decided_at`, `Pairing.removed_by_id` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_pairings.rb`
- [X] T128 [P] [US4] Implement the `DiscourseCommunityLinks::PairingTag` model (per data-model.md `PairingTag.user_id` unique with `PairingTag.link_id`; `PairingTag.email_digest` computed with a local key and never serialized) in `plugins/discourse-community-links/app/models/discourse_community_links/pairing_tag.rb`
- [X] T129 [P] [US4] Implement the `DiscourseCommunityLinks::Pairing` model (enum per data-model.md `Pairing.status`; the data-model.md Pairing **Rules**; author resolution `confirmed → Pairing.user_id`, otherwise the shadow account) with a fabricator in `plugins/discourse-community-links/spec/fabricators/community_links_fabricator.rb`, in `plugins/discourse-community-links/app/models/discourse_community_links/pairing.rb`
- [X] T130 [P] [US4] Implement `Pairing::BlindEvaluator`: RSA blind signatures per RFC 9474 (deterministic variant) with Ruby OpenSSL big-number operations only — blind, evaluate, finalise, and `tag = SHA-256(signature(normalised email))` (research R9; no new gem) in `plugins/discourse-community-links/lib/discourse_community_links/pairing/blind_evaluator.rb`
- [X] T131 [US4] Implement `Pairing::TagStore`: which local users qualify (active, not staged/suspended/silenced/anonymised, confirmed primary email), batched blinded requests to the partner's evaluate endpoint, storing tags, refreshing when `PairingTag.email_digest` no longer matches, deleting tags with the link, in `plugins/discourse-community-links/lib/discourse_community_links/pairing/tag_store.rb`
- [X] T132 [P] [US4] Implement `Jobs::CommunityLinks::EvaluatePairingTags` (batched, per active link, within the partner's daily budget) in `plugins/discourse-community-links/app/jobs/regular/community_links/evaluate_pairing_tags.rb`
- [X] T133 [US4] Implement the signed evaluate endpoint of contracts/partner-protocol.md §4.3 (≤ 500 blinded values; per-link daily budget from `community_links_pairing_evaluations_per_day`; volume recorded for the activity page; no email, hash or user identifier in either direction) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/pairing_controller.rb`, with the route in `plugins/discourse-community-links/config/routes.rb`
- [X] T134 [US4] Add `pairing_tag` to the author reference for authors whose email is verified on this site (contracts/partner-protocol.md §5.3) in `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb`
- [X] T135 [US4] Implement `Pairing::Detect` (store the incoming tag on `RemoteAuthor.pairing_tag`; on a match with a qualifying local user create one `invited` pairing and a notification; never for a remote author with a declined/removed pairing; send nothing to the partner — FR-038–FR-040) in `plugins/discourse-community-links/app/services/discourse_community_links/pairing/detect.rb`, called from `plugins/discourse-community-links/app/services/discourse_community_links/remote_author/provision.rb`
- [X] T136 [US4] Add `can_decide_community_pairing?` (the pairing's own user in an interactive session, not an API key) and `can_remove_community_pairing?` (owner or site admin) to `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb`
- [X] T137 [US4] Implement `Pairing::Confirm`, `Pairing::Decline` and `Pairing::Remove` (policies from the Guardian methods; confirm enqueues re-attribution; decline and remove are remembered; no partner call) in `plugins/discourse-community-links/app/services/discourse_community_links/pairing/confirm.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/pairing/decline.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/pairing/remove.rb`
- [X] T138 [P] [US4] Implement `Jobs::CommunityLinks::ReassignPairedPosts` (re-own the remote author's existing mirrored posts on that link with `PostOwnerChanger`, inside `applying_inbound` so nothing is echoed) in `plugins/discourse-community-links/app/jobs/regular/community_links/reassign_paired_posts.rb`
- [X] T139 [US4] Resolve the author of a mirrored post through the confirmed pairing (else the shadow account), keep treating it as member content, and refuse with `author_restricted` when the resolved account is suspended or silenced (FR-038, FR-042, FR-043) in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_post.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_topic.rb`
- [X] T140 [US4] Set pairings to `removed` on `user_destroyed`, `user_anonymized` and `merging_users`, and refresh the user's pairing tag on a primary email change, in `plugins/discourse-community-links/plugin.rb`
- [X] T141 [US4] Implement the member pairing endpoints of contracts/management-api.md §3 in `plugins/discourse-community-links/app/controllers/discourse_community_links/pairings_controller.rb` with `plugins/discourse-community-links/app/serializers/discourse_community_links/pairing_serializer.rb` (partner title, remote username and name, server-built profile URL, sample mirrored post, status; never a tag or email), and the admin `DELETE pairings/:id` in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/pairings_controller.rb`, with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T142 [US4] Add `community_link_member` (`partner_title`, `profile_url` built server-side from the link's stored `Link.partner_base_url` plus the URL-encoded `RemoteAuthor.remote_username`) to the user and user-card serializers for shadow accounts only, and `pending_community_pairings_count` to the current-user serializer (contracts/management-api.md §4, FR-037) in `plugins/discourse-community-links/plugin.rb`, updating the typed user `Fields` interfaces and type tests in the same change if those models are typed
- [X] T143 [P] [US4] Implement the "Member of <partner>" user card note with the partner profile link (`user-card-after-metadata` outlet; template-only) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-user-card-note.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-after-metadata/community-links-user-card-note.gjs`
- [X] T144 [US4] Implement the preferences pairing page (route under user preferences, `user-preferences-nav` connector, invitation component with the "confirm only if you created that account" explanation and the statement that the partner can then post as you in topics shared on that link, confirm/decline/remove) in `plugins/discourse-community-links/assets/javascripts/discourse/routes/preferences-community-links.js`, `plugins/discourse-community-links/assets/javascripts/discourse/templates/preferences-community-links.gjs`, `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-pairing-invitation.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-preferences-nav/community-links-pairing.gjs`
- [X] T145 [P] [US4] QUnit component tests for the user card note and the pairing invitation in `plugins/discourse-community-links/test/javascripts/components/community-links-identity-test.gjs`

**Checkpoint**: Remote authors are safe and recognisable; pairing works only by the owner's confirmation

---

## Phase 7: User Story 5 - Moderation travels (Priority: P2)

**Goal**: Closing, archiving, pinning, unlisting, deleting, recovering and hiding mirror to the other site; the partner's moderators get exactly category group moderation through a per-bridge group that follows the partner's reports; flags create a review item on both sites and only post-level outcomes cross.

**Independent Test**: On an active two-way bridge, change a mirrored topic's status and delete/recover a post on one side and verify the other; send a moderators snapshot and verify group membership follows it; flag a mirrored post and verify one review item per site that resolves together with no account-level effect.

### Tests for User Story 5 ⚠️

- [X] T146 [P] [US5] Service specs for `Inbound::ApplyStatus`, `Inbound::ApplyModerators` and `Inbound::ApplyFlag` (each status and its reversal; delete/recover; hidden/unhidden; actor not allowed by the local guardian → `actor_not_allowed`; target not shared on the bridge refused — scenario 5.6) in `plugins/discourse-community-links/spec/services/inbound/` (one file per service)
- [X] T147 [P] [US5] Spec for `PartnerModeratorsGroup`: created with the attributes of FR-044; uniquified name; membership or settings changes refused unless from reconcile or a site admin (FR-046); detach and empty (FR-047) in `plugins/discourse-community-links/spec/lib/partner_moderators_group_spec.rb`
- [X] T148 [P] [US5] Security regression #9 of quickstart.md: a snapshot that drops a moderator removes them without a new post; a blocked moderator is not re-added by a later snapshot; removing the bridge detaches and empties the group; a member of a partner-moderators group cannot use the bridge-manager endpoints and can do nothing beyond category group moderation (FR-050) in `plugins/discourse-community-links/spec/security/partner_moderators_spec.rb`
- [X] T149 [P] [US5] Security regression #10 of quickstart.md: a flag resolved with suspend/silence/delete-user sends a post-level outcome only; no account change on the other site; no flagger identity or message in any payload; an inbound account-level outcome is rejected as `invalid`, in `plugins/discourse-community-links/spec/security/flags_spec.rb`
- [X] T150 [P] [US5] Request spec for the admin moderator-block endpoints of contracts/management-api.md §1 (admin only; `201`/`204`) in `plugins/discourse-community-links/spec/requests/admin/moderator_blocks_spec.rb`

### Implementation for User Story 5

- [X] T151 [P] [US5] Migration creating `community_links_moderator_blocks` exactly as data-model.md defines `ModeratorBlock.bridge_id`, `ModeratorBlock.remote_author_id`, `ModeratorBlock.blocked_by_id` in `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_moderator_blocks.rb`
- [X] T152 [P] [US5] Implement the `DiscourseCommunityLinks::ModeratorBlock` model (per data-model.md `ModeratorBlock.remote_author_id` unique with `ModeratorBlock.bridge_id`) in `plugins/discourse-community-links/app/models/discourse_community_links/moderator_block.rb`
- [X] T153 [US5] Add payloads for `topic.status`, `post.deleted`, `post.recovered`, `post.hidden`, `post.unhidden`, `flag.created`, `flag.resolved` and `moderators.snapshot` per contracts/partner-protocol.md §5.2 (flag payloads carry post reference and flag type/outcome only; account-level actions mapped to their post-level part) to `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb`
- [X] T154 [US5] Wire outbound handlers for `topic_closed` and the other status changes (archived, pinned, unlisted and reversals), `post_destroyed`, `post_recovered`, `topic_trashed`, `topic_recovered`, `post_hidden`/unhidden, `flag_created` and `reviewable_transitioned_to` through `Outbound::Enqueuer` (FR-022, FR-048, FR-049) in `plugins/discourse-community-links/plugin.rb`
- [X] T155 [US5] Implement `Inbound::ApplyStatus` for `topic.status`, `post.deleted`, `post.recovered`, `post.hidden`, `post.unhidden` through core paths as the actor's local identity **with guardian checks on**, refusing `actor_not_allowed` otherwise (research R8, FR-050) in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_status.rb`, dispatched from `plugins/discourse-community-links/app/jobs/regular/community_links/apply_delivery.rb`
- [X] T156 [US5] Implement `PartnerModeratorsGroup` (`create` with name `<category-slug>-partner-mods` uniquified, staff-only visibility and member visibility, not mentionable or messageable, no public admission or requests, no owners, added to the category's moderation groups, id stored in `Bridge.partner_moderators_group_id`; `reconcile`; `detach` removing it from the category and emptying it) and the guard refusing other membership/settings changes (FR-044, FR-046, FR-047, research R10) in `plugins/discourse-community-links/lib/discourse_community_links/partner_moderators_group.rb` and `plugins/discourse-community-links/plugin.rb`
- [X] T157 [US5] Create the partner-moderators group and send the first snapshot when a bridge becomes active, in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/activate.rb`
- [X] T158 [US5] Build and send `moderators.snapshot` (site staff and members of the category's moderation groups, excluding any partner-moderators group, capped at 500 with `truncated`) on activation, on relevant group/role changes and daily, in `plugins/discourse-community-links/app/jobs/scheduled/community_links/send_moderator_snapshots.rb` and handlers in `plugins/discourse-community-links/plugin.rb`
- [X] T159 [US5] Implement `Inbound::ApplyModerators`: resolve each reported user to their local account for this link (confirmed pairing, else shadow, provisioning if needed), set `RemoteAuthor.reports_moderator`, reconcile group membership to snapshot minus `ModeratorBlock` rows, record `Bridge.moderators_snapshot_at` (FR-045) in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_moderators.rb`
- [X] T160 [US5] Implement `Inbound::ApplyFlag`: `flag.created` raises the same flag type as the system user with a "flagged on <partner>" note; `flag.resolved` accepts only the fixed post-level outcomes and performs the matching reviewable action as the actor's local identity, guardian-checked (FR-049, research R10) in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_flag.rb`
- [X] T161 [US5] Implement `ModeratorBlock::Create` (admin policy; remove from the group and block; logs `partner_moderator_blocked`) and `ModeratorBlock::Destroy` in `plugins/discourse-community-links/app/services/discourse_community_links/moderator_block/create.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/moderator_block/destroy.rb`, with the admin endpoints in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/moderator_blocks_controller.rb` and routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T162 [P] [US5] Add partner moderators with remove-and-block / unblock controls to the admin bridges list in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-bridge-moderators.gjs`

**Checkpoint**: Moderation state and flags stay in step across both sites, bounded by category group moderation

---

## Phase 8: User Story 6 - Images and attachments come across (Priority: P2)

**Goal**: Images, attachments and avatars in mirrored posts are copied to local storage through the per-link host policy, verified against the announced fingerprint and the site's file-type rules, and keep working when the partner is unreachable.

**Independent Test**: Mirror a post with an image and an attachment and verify the local copies are referenced; then verify refusal for an oversized file, a disallowed type, a host outside the link's list, an unapproved private host, loopback/link-local/metadata addresses and a redirect off the list — with the post still created each time.

### Tests for User Story 6 ⚠️

- [X] T163 [P] [US6] Spec for `Media::Fetcher`: policy consulted on every hop; at most 3 redirects; redirect to a host not allowed for the link abandoned; streamed size cap; wall-clock timeout; plain HTTP only from an approved private host with `HostApproval.allow_plain_http` in `plugins/discourse-community-links/spec/lib/media/fetcher_spec.rb`
- [X] T164 [P] [US6] Request spec for contracts/partner-protocol.md §4.4: signed only; served only when the upload is referenced by a post currently shared with the calling link or is the avatar of an author with such a post; `404` otherwise (including after unshare and for another link's uploads); response headers; redirect target on a manifest upload host, in `plugins/discourse-community-links/spec/requests/partner/media_spec.rb`
- [X] T165 [P] [US6] Job spec for `ImportMedia` (local copy referenced; over-limit, per-post cap of 20, unreachable partner → post intact with original reference, failure recorded, `SharedPost.media_pending` set and retried on next mirror) in `plugins/discourse-community-links/spec/jobs/regular/community_links/import_media_spec.rb`
- [X] T166 [P] [US6] Security regressions #6, #7 and #12 of quickstart.md: manifest host on a private address with no approval → no connection, shown pending; approved host whose address later changes refused; loopback/link-local/metadata refused even when approved; plain-HTTP media from a non-approved host and any plain-HTTP protocol call refused; disallowed file type, SHA-256 mismatch and off-list redirect leave the post created, original reference kept, failure recorded and nothing stored, in `plugins/discourse-community-links/spec/security/media_spec.rb`
- [X] T167 [P] [US6] Request and service specs for host approval (`PUT links/:id/hosts/:host.json`: admin only; resolved addresses returned; approve/revoke; unapprovable addresses; refused while the operator switch is off) in `plugins/discourse-community-links/spec/requests/admin/hosts_spec.rb` and `plugins/discourse-community-links/spec/services/host_approval/approve_spec.rb`

### Implementation for User Story 6

- [X] T168 [P] [US6] Implement `Media::Exporter`: opaque tokens for uploads, upload descriptors (filename, size, SHA-256, short URL, ref) and the authorisation rule "referenced by a post currently shared with this link, or avatar of an author with such a post" (FR-058, research R11) in `plugins/discourse-community-links/lib/discourse_community_links/media/exporter.rb`
- [X] T169 [US6] Implement the signed media endpoint of contracts/partner-protocol.md §4.4 (stream, or `302` to a short-lived URL on a manifest upload host; attachment disposition; `nosniff`) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/media_controller.rb`, with the route in `plugins/discourse-community-links/config/routes.rb`
- [X] T170 [US6] Fill `uploads[]` and the author `avatar` descriptor from `Media::Exporter` for eligible posts in `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb`
- [X] T171 [P] [US6] Implement `Media::Fetcher` on `FinalDestination::HTTP` with its own redirect loop (max 3), `Media::HostPolicy` and address pinning before every connection, wall-clock timeout and a streamed cap from `community_links_upload_max_size_mb` (FR-051–FR-056, research R11) in `plugins/discourse-community-links/lib/discourse_community_links/media/fetcher.rb`
- [X] T172 [US6] Implement `Jobs::CommunityLinks::ImportMedia`: at most 20 files per post; verify size and SHA-256 against the signed descriptor and discard on mismatch; create the upload for the author's **shadow** account through `UploadCreator` so the site's accepted file types apply (if the plugin size limit cannot be honoured without skipping validations, do the type check in the plugin with the same site settings — research R11 "to verify"); rewrite references in `raw` to the local copies; on any failure keep the post, rewrite to the original absolute URL, record it on the delivery and set `SharedPost.media_pending`, in `plugins/discourse-community-links/app/jobs/regular/community_links/import_media.rb`
- [X] T173 [US6] Call media import when applying `post.created`/`post.edited`, and retry pending imports the next time the post is mirrored (scenario 6.8), in `plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_post.rb`
- [X] T174 [US6] Import remote author avatars (re-import when `RemoteAuthor.avatar_sha256` changes) and the partner logo into `Link.partner_logo_upload_id` through the same fetcher and policy in `plugins/discourse-community-links/app/services/discourse_community_links/remote_author/provision.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_manifest.rb`
- [X] T175 [P] [US6] Implement `HostApproval::Approve` (admin policy; resolves the host and records the addresses shown to the admin in `HostApproval.resolved_addresses`; refuses unapprovable addresses and when `community_links_allow_private_network_hosts` is off; optional `HostApproval.allow_plain_http`; logs `host_approved`) and `HostApproval::Revoke` (logs `host_revoked`) in `plugins/discourse-community-links/app/services/discourse_community_links/host_approval/approve.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/host_approval/revoke.rb`
- [X] T176 [US6] Implement the admin host endpoint `PUT links/:id/hosts/:host.json` and include host approvals and `pending_host_approvals` in the link serializers, in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/hosts_controller.rb`, `plugins/discourse-community-links/app/serializers/discourse_community_links/link_detail_serializer.rb` and `plugins/discourse-community-links/config/routes.rb`
- [X] T177 [P] [US6] Implement the link detail *Hosts* tab (pending/approved/revoked hosts, resolved addresses shown in the confirmation dialog, operator-switch-off state, pending-approval indicator on the links list) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-hosts.gjs`

**Checkpoint**: Mirrored posts are self-contained; no fetch reaches an address the local admin has not approved for that link

---

## Phase 9: User Story 7 - Pause, remove and unlink (Priority: P2)

**Goal**: Bridge managers can pause, resume and remove a bridge; an admin can remove a link; from that moment nothing crosses in either direction whatever a delivery claims, and shared topics stay with a "shared until" notice.

**Independent Test**: Pause a bridge, create activity on both sides and verify nothing is sent or applied; resume and verify held deliveries go out in order. Remove the link, send a correctly formed delivery stamped before the removal, and verify `401` and no change.

### Tests for User Story 7 ⚠️

- [X] T178 [P] [US7] Service specs for `Bridge::Pause`, `Bridge::Resume`, `Bridge::Remove` and `Link::Remove` (held then released in order; dropped after 7 days and listed; bridges removed, outbound cancelled, secrets and keys nulled, host approvals and pairing tags deleted, shared topics `ended`, groups detached, partner notified — data-model.md → Retention and cleanup) in `plugins/discourse-community-links/spec/services/bridge/` and `plugins/discourse-community-links/spec/services/link/remove_spec.rb`
- [X] T179 [P] [US7] Request spec for `POST /community-links/link/remove` and the `pause`/`resume`/`remove` bridge events (signed only; idempotent; local state marked removed with `Link.removed_by` = partner) and for the management `pause`/`resume`/`DELETE` endpoints and admin `DELETE links/:id` (requires `confirmed: true`) / `DELETE bridges/:id` in `plugins/discourse-community-links/spec/requests/partner/link_spec.rb` and `plugins/discourse-community-links/spec/requests/removal_spec.rb`
- [X] T180 [P] [US7] Security regression #8 of quickstart.md: after link removal a correctly formed delivery with an old `queued_at` gets `401` and applies nothing; nothing further is sent; approvals for the removed link have no effect; an unsigned `link_removed`/`bridge_gone` answer changes nothing (SC-004) in `plugins/discourse-community-links/spec/security/link_removal_spec.rb`
- [X] T181 [P] [US7] System spec for the "This conversation was shared with … until <date>" notice and for pausing/resuming/removing from the bridge-manager page in `plugins/discourse-community-links/spec/system/shared_topic_notice_spec.rb`

### Implementation for User Story 7

- [X] T182 [US7] Implement `Bridge::Pause` and `Bridge::Resume` for both the manager action and the partner's signed event (set `Bridge.paused_by`/`Bridge.paused_at`; notify the partner; on resume release held deliveries in sequence order; log `bridge_paused`/`bridge_resumed`) in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/pause.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridge/resume.rb`
- [X] T183 [US7] Hold instead of send while a bridge is paused or `community_links_enabled` is off, and release on resume or re-enable (`site_setting_changed`), using the `held` state of data-model.md `Delivery.status`, in `plugins/discourse-community-links/lib/discourse_community_links/outbound/enqueuer.rb`, `plugins/discourse-community-links/app/jobs/regular/community_links/send_delivery.rb` and `plugins/discourse-community-links/plugin.rb`
- [X] T184 [P] [US7] Implement the scheduled job marking deliveries held longer than 7 days `dropped` in `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire_held_deliveries.rb`
- [X] T185 [US7] Implement `Bridge::Remove` (manager, admin, partner event, or signed `bridge_gone`: mark removed, cancel queued/held deliveries, set its shared topics `ended` with `SharedTopic.ended_at`, detach and empty the partner-moderators group when present, notify the partner, log `bridge_removed`) in `plugins/discourse-community-links/app/services/discourse_community_links/bridge/remove.rb`
- [X] T186 [US7] Implement `Link::Remove` as the single place a link becomes `removed` (data-model.md Link **Rules**): in one transaction mark the link removed with `Link.removed_at`/`Link.removed_by`, null `Link.secret_ciphertext`, `Link.previous_secret_ciphertext` and `Link.pairing_private_key_ciphertext`, delete host approvals and pairing tags, remove every bridge, cancel outbound deliveries; send the signed removal notice **before** discarding the secret, best effort and without retry dependence; log `link_removed` (FR-059, FR-060, scenario 7.7) in `plugins/discourse-community-links/app/services/discourse_community_links/link/remove.rb`
- [X] T187 [US7] Implement the signed `POST /community-links/link/remove` endpoint (idempotent) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/link_controller.rb` and add the `pause`, `resume` and `remove` events to `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/bridges_controller.rb`, with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T188 [US7] Act on a **signed** `bridge_gone` (→ `Bridge::Remove`) or `link_removed` (→ `Link::Remove` as removed by partner) answer when sending; unsigned ones stay ordinary failures (FR-033) in `plugins/discourse-community-links/app/jobs/regular/community_links/send_delivery.rb`
- [X] T189 [US7] Add `pause`, `resume` and `destroy` to `plugins/discourse-community-links/app/controllers/discourse_community_links/category_bridges_controller.rb`, `destroy` (requiring `confirmed: true`) to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `destroy` to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/bridges_controller.rb`, with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T190 [US7] Remove the bridge when its category is deleted, and notify bridge managers when a bridged category's audience is narrowed that the partner copy's audience is unchanged (edge cases; research R12) in `plugins/discourse-community-links/plugin.rb`
- [X] T191 [US7] Add `community_link_share` (`partner_title`, `state`, `ended_at`) to the topic view serializer for shared topics only (contracts/management-api.md §4, FR-061) in `plugins/discourse-community-links/plugin.rb`, updating the typed topic `Fields` interface and type test in the same change if that model is typed
- [X] T192 [P] [US7] Implement the shared-topic notice above the post stream (`topic-above-post-stream` outlet; "no longer shared" for suspended topics, "shared with … until <date>" for ended ones) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-shared-topic-notice.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-links-shared-topic-notice.gjs`
- [X] T193 [P] [US7] Add pause/resume/remove controls to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links-bridge-list.gjs`, a remove control to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-bridges-list.gjs`, and a remove-link confirmation explaining that replies in transit are lost to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-overview.gjs`

**Checkpoint**: Sharing can be stopped immediately at bridge or link level, and stays stopped

---

## Phase 10: User Story 8 - Run and observe links (Priority: P3)

**Goal**: Admins can rotate a link's secret without interrupting traffic, see delivery volumes, failures, refusals and latency per link, get the FR-066 measurements as reports, and find every administrative action in the staff action log.

**Independent Test**: With an active link carrying simulated traffic, rotate the secret and verify old-secret traffic is accepted for 24 hours only; open the activity endpoint and verify the figures; verify one staff action log entry per FR-064 action.

### Tests for User Story 8 ⚠️

- [X] T194 [P] [US8] Service and request specs for rotation: new secret accepted immediately; previous accepted until `Link.previous_secret_expires_at` and refused after; cleared by the scheduled job; admin only; `204` (FR-007, scenario 8.2) in `plugins/discourse-community-links/spec/services/link/rotate_secret_spec.rb` and `plugins/discourse-community-links/spec/requests/partner/link_rotate_spec.rb`
- [X] T195 [P] [US8] Request spec for `GET links/:id/activity.json` (per-day counts by direction, failures with latest error, refusals by reason, throttling, pairing evaluations, median latency, 30 days; admin only; no payload content) in `plugins/discourse-community-links/spec/requests/admin/activity_spec.rb`
- [X] T196 [P] [US8] Spec asserting a staff action log entry of the right type, with the acting user and without secrets or codes, for every action in FR-064 / contracts/management-api.md §5 in `plugins/discourse-community-links/spec/lib/staff_log_spec.rb`
- [X] T197 [P] [US8] Specs for the FR-066 reports and for the problem check raised when category group moderation is turned off while the feature is enabled in `plugins/discourse-community-links/spec/lib/reports_spec.rb` and `plugins/discourse-community-links/spec/lib/problem_check/category_group_moderation_spec.rb`

### Implementation for User Story 8

- [X] T198 [US8] Implement `Link::RotateSecret` (admin policy; generate a new secret; deliver it signed with the current one; keep the old one in `Link.previous_secret_ciphertext` with `Link.previous_secret_expires_at` = now + 24 h; log `secret_rotated`) in `plugins/discourse-community-links/app/services/discourse_community_links/link/rotate_secret.rb`, and the receiving `POST /community-links/link/rotate` in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/link_controller.rb`
- [X] T199 [P] [US8] Implement the scheduled job clearing expired previous secrets in `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire_previous_secrets.rb`
- [X] T200 [US8] Add `rotate_secret` (`204`) to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` with its route, and a rotate control with confirmation to `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-overview.gjs`
- [X] T201 [US8] Implement the activity query (30 days over `community_links_deliveries` using the (`link_id`, `created_at`) index: per-day counts by `Delivery.direction` and `Delivery.status`, failures with latest `Delivery.last_error`, refusals by `Delivery.refusal_reason`, throttling, pairing-evaluation volume, median latency with `percentile_cont(0.5)` — research R15) in `plugins/discourse-community-links/lib/discourse_community_links/activity_report.rb`, served by `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb` with its route in `plugins/discourse-community-links/config/routes.rb`
- [X] T202 [P] [US8] Implement the link detail *Activity* tab (per-day in/out, failures with latest error, refusals, throttling, median latency) in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links-link-activity.gjs`
- [X] T203 [P] [US8] Register the FR-066 admin reports with `add_report` (sites' active links, bridges per link, mirrored posts per week, paired versus shadow share, time to first reply bridged versus non-bridged) in `plugins/discourse-community-links/lib/discourse_community_links/reports.rb` and `plugins/discourse-community-links/plugin.rb`
- [X] T204 [P] [US8] Implement and register the problem check for category group moderation being off while the feature is enabled (research R14) in `plugins/discourse-community-links/lib/discourse_community_links/problem_check/category_group_moderation.rb`
- [X] T205 [US8] Close any gap the staff-log spec finds so every FR-064 action is logged from its service, with translated action names in `plugins/discourse-community-links/config/locales/client.en.yml`

**Checkpoint**: All user stories are independently functional and operable

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification, documentation and hand-off

- [X] T206 [P] Write `plugins/discourse-community-links/README.md`: what the feature does, the trust boundaries table from plan.md, a pointer to the protocol contract, the consequence that a backup restored with a different `secret_key_base` needs re-linking (research R4), the operator switch `community_links_allow_private_network_hosts`, and the seven open items for sign-off from plan.md stated as unresolved
- [X] T207 [P] Add an index spec that fails if any of the twelve numbered security regressions of quickstart.md, or the four "Plus" checks beneath that table, has no corresponding example, in `plugins/discourse-community-links/spec/security/coverage_index_spec.rb`
- [X] T208 [P] Add the load check of quickstart.md §3 (20 signed deliveries/s for 5 minutes across 50 topics through the partner simulator; reports receive p95, share applied within 10 s, and `429` behaviour above the limit — SC-001, SC-007) as a script in `plugins/discourse-community-links/script/community_links_load_check.rb`
- [X] T209 Review every query added in `plugins/discourse-community-links/app` and `plugins/discourse-community-links/lib` for N+1s, batching (`find_each`/`in_batches`) and index use, confirming with `explain` for the receive path, the activity query and the prune job
- [X] T210 [P] Review `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` for sentence case, placeholders instead of split strings, and that partner-supplied values (title, names, usernames) are only ever rendered escaped in `plugins/discourse-community-links/assets/javascripts/discourse/components/` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/`
- [X] T211 Confirm no file under the JSON:API Kit paths of `CODEOWNERS` and no core table changed (`git diff --stat` against the base), and that any core extension point added under research R8 is mechanism-named and has its own core spec; record the result in `plugins/discourse-community-links/README.md`
- [X] T212 Run `bin/rspec plugins/discourse-community-links/spec` and `bin/qunit plugins/discourse-community-links/test/javascripts` and fix failures without weakening any security regression in `plugins/discourse-community-links/spec/security/`
- [X] T213 Run the manual two-site walkthrough of `specs/001-community-links/quickstart.md` §2 where two HTTPS sites are available; otherwise report it as not run
- [X] T214 Run `bin/lint --fix` once on the files changed under `plugins/discourse-community-links/` (and any core file touched) and fix what it reports

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion; see the story graph below
- **Polish (Phase 11)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup → Foundational → US1 (link) → US2 (bridge) → US3 (mirror)  ← MVP ends here
                                                     ├─→ US4 (identity)
                                                     ├─→ US5 (moderation)   [uses US4 pairing when present]
                                                     ├─→ US6 (media)
                                                     ├─→ US7 (pause / remove / unlink)
                                                     └─→ US8 (operate)       [can start after US1 for rotation]
```

- **User Story 1 (P1)**: After Foundational. No dependency on other stories.
- **User Story 2 (P1)**: Needs an active link (US1). Testable alone with fabricated links and the simulator.
- **User Story 3 (P1)**: Needs an active bridge (US2). Provides the outbox, receive path and shadow accounts that US4–US8 extend.
- **User Story 4 (P2)**: After US3. Independent of US5–US8.
- **User Story 5 (P2)**: After US3. Works with shadow accounts alone; resolves to confirmed pairings once US4 exists.
- **User Story 6 (P2)**: After US3. Until it is done, mirrored posts keep original media references and private-network partners cannot be approved.
- **User Story 7 (P2)**: After US3. Its bridge/link removal detaches the partner-moderators group when US5 exists. Until it is done, a signed `bridge_gone`/`link_removed` answer is treated as an ordinary retryable failure.
- **User Story 8 (P3)**: Rotation needs only US1; the activity page and reports need US3.

The P1 stories are a chain by nature (link → bridge → mirror); the P2 stories are independent of one another and can be built in parallel after US3.

### Within Each User Story

- Tests are written first and must fail before implementation
- Migrations before models; models before services; services before controllers; backend endpoints before the UI that calls them
- Tasks that name the same file (`plugin.rb`, `config/routes.rb`, `guardian_extension.rb`, `payload_builder.rb`, `apply_post.rb`, `send_delivery.rb`, the fabricator file) are sequential even across stories
- Story complete and its checkpoint verified before moving to the next priority

### Parallel Opportunities

- Setup: settings, validator, locales and the validator spec
- Foundational: the three migrations; signer, secret box, site identity, guardian extension, staff log; all specs once their subject exists
- Every story: all test tasks marked [P]; all migrations marked [P]; frontend components marked [P] once their endpoint exists
- After US3: US4, US5, US6 and US7 by different developers, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Request spec for the manifest in plugins/discourse-community-links/spec/requests/partner/manifest_spec.rb"
Task: "Request spec for the handshake in plugins/discourse-community-links/spec/requests/partner/handshake_spec.rb"
Task: "Request spec for admin link endpoints in plugins/discourse-community-links/spec/requests/admin/links_spec.rb"
Task: "Spec for the link code in plugins/discourse-community-links/spec/lib/protocol/link_code_spec.rb"

# Launch independent implementation pieces together:
Task: "Migration creating community_links_link_invitations"
Task: "Link code in plugins/discourse-community-links/lib/discourse_community_links/protocol/link_code.rb"
Task: "Manifest endpoint in plugins/discourse-community-links/app/controllers/discourse_community_links/partner/manifest_controller.rb"

# Once the admin endpoints exist, launch the UI components together:
Task: "Links list component"
Task: "Invite form and one-time code modal"
Task: "Accept form"
```

## Parallel Example: User Story 2

```bash
Task: "Migration creating community_links_bridges"
Task: "Migration creating community_links_offered_categories"
Task: "Outbound::Coverage audience comparison in plugins/discourse-community-links/lib/discourse_community_links/outbound/coverage.rb"

# After the bridge-manager endpoints exist:
Task: "Bridge list component"
Task: "Proposal form"
Task: "Audience confirmation component"
Task: "Category page entry connector"
```

## Parallel Example: User Story 3

```bash
# Four migrations together, then:
Task: "Outbound::Eligibility in plugins/discourse-community-links/lib/discourse_community_links/outbound/eligibility.rb"
Task: "Outbound::MentionMapper in plugins/discourse-community-links/lib/discourse_community_links/outbound/mention_mapper.rb"
Task: "applying_inbound context in plugins/discourse-community-links/lib/discourse_community_links/inbound_context.rb"
Task: "SharedPost and CategoryMap models"
Task: "RemoteAuthor model"
```

## Parallel Example: User Stories 4–7

```bash
# After US3, one developer per story:
Developer A (US4): "Pairing::BlindEvaluator" + "PairingTag/Pairing migrations and models"
Developer B (US5): "ModeratorBlock migration and model" + "PartnerModeratorsGroup"
Developer C (US6): "Media::Exporter" + "Media::Fetcher" + "HostApproval::Approve/Revoke"
Developer D (US7): "expire_held_deliveries job" + "shared-topic notice component"
```

## Parallel Example: User Story 8

```bash
Task: "expire_previous_secrets job"
Task: "Activity tab component"
Task: "FR-066 reports"
Task: "Category group moderation problem check"
```

---

## Implementation Strategy

### MVP First (User Stories 1–3)

Plan.md defines the minimum viable product as Stories 1–3 with remote authors: a link alone, or a bridge alone, delivers nothing a member can see.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1 → **STOP and VALIDATE** linking on its own
4. Complete Phase 4: User Story 2 → **STOP and VALIDATE** bridging on its own
5. Complete Phase 5: User Story 3 → **STOP and VALIDATE** mirroring, including its security regressions
6. Demo behind the off-by-default switch. Do not enable for real partners before US7 (immediate unlinking) is done.

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → US2 → US3 → MVP demo
3. US7 (stop sharing) and US6 (media) → fit for design-partner beta
4. US4 (identity) and US5 (moderation) → feature-complete for the spec's P2 scope
5. US8 (operate) → ready for general availability, after Polish and the open sign-offs

Each story adds value without breaking the previous ones; each checkpoint is a point to run that story's specs and the security suite so far.

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. One or two developers take US1 → US2 → US3 in order (backend and frontend tasks marked [P] split naturally)
3. After US3: one developer each on US4, US5, US6, US7; US8 rotation can start as soon as US1 is done
4. Agree an owner for the shared files (`plugin.rb`, `config/routes.rb`, `payload_builder.rb`, `apply_post.rb`, `send_delivery.rb`) to avoid conflicts

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing; commit after each task or logical group
- Stop at any checkpoint to validate the story independently

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided from the design documents.

- **Tests are included**, because plan.md, research R16 and quickstart.md require them and name twelve security regressions that must exist.
- **Entity placement**: `Link`, `HostApproval` and `Delivery` are Foundational because signature verification, connection vetting and the delivery record are used by every story. Every other table is created in the first story that needs it.
- **`Media::HostPolicy` is Foundational, not part of User Story 6**, because research R11 applies the same policy to protocol calls to the partner's own host. Building the client first and the policy later would leave an interval in which the plugin could connect to private addresses; this order avoids it. Host approval services and UI stay in US6.
- **Shadow account restrictions (`ShadowAccountGuard`) are in User Story 3**, alongside provisioning, so that no shadow account ever exists without them. User Story 4 holds their regression spec, the profile card and pairing.
- **`Link::ConfirmHandshake` and the `complete_handshake` job** are not named in plan.md's service/job lists; they follow from contracts/partner-protocol.md §3.1 (`202`, "inviter will call back") and §3.2 (the acceptor's endpoint).
- **Pairing key pairs are generated during the handshake (US1)** because contracts/partner-protocol.md §3.2 exchanges `pairing_public_key` there; they are first used in US4.
- **Signed `bridge_gone`/`link_removed` handling is in User Story 7**, where `Bridge::Remove` and `Link::Remove` live, so removal has exactly one implementation (data-model.md Link **Rules**).
- **The mirrored-post badge is in User Story 3** (scenario 3.1 requires it); the user card note is in User Story 4.
- data-model.md is canonical where research.md differs in naming: the edit tie-break column is `SharedPost.content_site` (research R8 calls it `content_site_id`).

### Not resolved by these tasks

- The seven **open items for sign-off** in plan.md remain open. In particular the spec's twelve deviations from the PRD have not been confirmed by the PM, eng lead or hosting reviewer, and the blinded pairing protocol needs a cryptography review before release (fallback: member-initiated pairing). These tasks implement the spec and plan as written; they do not constitute that sign-off.
- `.specify/memory/constitution.md` is still an unfilled template, so no constitution principles were applied; the gates are the repository rules in `CLAUDE.md`.

### Decisions made during implementation

Nobody was available to answer questions; these were decided while implementing and are recorded here as the skill asks.

- **Checklist gate**: `checklists/requirements.md` was complete (16/16), so implementation proceeded. `.specify/extensions.yml` does not exist, so no pre- or post-implementation hooks were run.
- **Bundled-plugin registration (T001)**: besides the plugin directory, the plugin is registered the way every other bundled plugin is: `.gitignore`, `tsconfig.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `translator.yml`, `.github/labeler.yml` and `config/official_plugins.json`. Without the `.gitignore` entry the whole plugin is ignored by git. No core application code, no core table and no JSON:API Kit path is changed, and no core extension point was needed (T211, recorded in the plugin README).
- **`db/structure.sql` and model annotations are not regenerated.** `bin/rake db:dump_structure` lists bundled plugins from the committed tree, so it leaves this plugin out until it is committed. It was run and produced no change. It must be rerun, with `db:check_structure_dump` and `annotate:clean`, after the first commit.
- **T118 path**: the mirrored-post badge connector is at `assets/javascripts/discourse/connectors/post-meta-data-poster-name__after/community-links-post-badge.gjs`, because the outlet is rendered as a wrapper outlet and content after the poster name goes in its `__after` variant.
- **Helpers not named in plan.md or tasks.md** that the contracts required: services `Link::VerifyHandshake`, `Link::Probe`, `Link::Update`, `Link::AfterActivation`, `Bridge::ReceiveProposal`, `Bridge::OfferedList`; jobs `RefreshManifest`, `RefreshManifests`, `RetryStalledDeliveries`, `RefreshPairingTags`, `EvaluatePairingTags`, `ExpireHeldDeliveries`, `ExpirePreviousSecrets`, `SendModeratorSnapshots`; lib `Outbound::Outbox`, `AudienceWatch`, `PostBadges`, `EventHandlers`, `ApplyLimiter`, `Pairing::TagStore`; `PagesController` for the two HTML entry routes.
- **Protocol details fixed during implementation** (also in the README): responses are signed bound to the request signature; the wire sequence is allocated at first send; references carry `post_origin`/`reply_to_origin`; upload descriptors carry `url`; `category_path` entries are `{id, name}`; hide/unhide is honoured only for partner-origin posts; mirrored flags are raised as the system user; both sites' size limits apply to media; moderator snapshots are also refreshed daily. A repeated `link/remove` notice gets `401` because the first one discards the secrets.
- **Tags on mirrored topics**: existing tags are applied; a tag that does not exist locally is created only if the actor's local identity may create tags.
- **Edit conflicts**: the losing edit is recorded as a revision and followed by a revision restoring the winning text.
- **Backfill** counts only topics the bridge would share, scanning up to five times the limit.
- **Shadow accounts** can be suspended and silenced by staff through the ordinary paths; every credential path is refused. The user-card note follows core's `hide_new_user_profiles` rule and is therefore not shown where core hides the profile.
- **T207**: regressions are found by the label `regression N:` in an example or group description, the four additional checks by `plus:`.
- **T208**: the load-check script is written and syntax-checked; it was not run (it needs a running site and five minutes of sustained load).
- **T209**: the prune job was changed to delete link by link so it uses the `(link_id, created_at)` index; the receive path uses the unique `(link_id, direction, uid)` index and the activity query `(link_id, created_at)`.
- **T212 result**: `bin/rspec plugins/discourse-community-links/spec` — 526 examples outside `spec/system` and 9 system examples, 0 failures; `bin/qunit plugins/discourse-community-links/test/javascripts` — 27 tests, 0 failures.
- **T213**: the manual two-site walkthrough was **not run**; two HTTPS sites were not available.
- **T214**: `bin/lint` treats a plugin that is not yet committed as an external plugin and cannot install its workspace dependency, so the same linters it runs (rubocop, syntax_tree, prettier, eslint, stylelint, yaml-lint, i18n lint, settings lint) were run directly on the plugin's files; all are clean.

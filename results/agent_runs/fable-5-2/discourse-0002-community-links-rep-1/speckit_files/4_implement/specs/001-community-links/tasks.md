---

description: "Task list for Community Links — bridge categories between Discourse communities"
---

# Tasks: Community Links — bridge categories between Discourse communities

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/federation-protocol.md, contracts/internal-api.md, quickstart.md

**Tests**: Included. The spec requires verification by tests (SC-008: "verified by tests that attempt each"), plan.md makes RSpec/QUnit coverage a gate (G8) and a release gate (shadow users without an email row proven safe by specs), and research.md §14 defines the testing approach, including a dedicated `spec/security` directory written alongside the transport and applier.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Everything lives in one bundled plugin: `plugins/discourse-community-links/` (plan.md, "Structure Decision"). **No file outside that directory is created or modified.** All task paths are given from the repository root.
- Backend: `lib/discourse_community_links/`, `app/{controllers,models,serializers,services}/discourse_community_links/`, `app/jobs/{regular,scheduled}/discourse_community_links/`, `db/migrate/`, `config/`.
- Frontend: `assets/javascripts/discourse/` (site UI), `admin/assets/javascripts/admin/` (admin UI), `assets/stylesheets/`.
- Tests: `spec/` (RSpec, run with `bin/rspec`), `test/javascripts/` (QUnit, run with `bin/qunit`).
- Reference layouts to copy conventions from: `plugins/discourse-data-explorer` and `plugins/discourse-solved`.

## Conventions used in task descriptions

- **Design references**: "research §N" means `specs/001-community-links/research.md` section N; "protocol §N" means `specs/001-community-links/contracts/federation-protocol.md`; "internal-api §N" means `specs/001-community-links/contracts/internal-api.md`; "quickstart §N" means `specs/001-community-links/quickstart.md`.
- **Field citations**: column types, nullability, lengths, enum values, defaults and indexes are defined once, in `specs/001-community-links/data-model.md`. Tasks cite fields as `Entity.field` and do not repeat the constraints. Entity names resolve to data-model.md sections as follows:

  | Entity in tasks | data-model.md section (table) |
  |---|---|
  | `SiteIdentity` | "Site identity (not a table)" |
  | `Link` | "`community_links` — Link" |
  | `Host` | "`community_link_hosts` — hosts a link may be fetched from" |
  | `Bridge` | "`community_link_bridges` — Bridge" |
  | `SharedTopic` | "`community_link_shared_topics` — Shared topic record" |
  | `SharedPost` | "`community_link_shared_posts` — Shared post record" |
  | `RemoteAuthor` | "`community_link_remote_authors` — Remote author record" |
  | `EmailFingerprint` | "`community_link_email_fingerprints` — Email fingerprint" |
  | `Delivery` | "`community_link_deliveries` — Delivery" |
  | `SharedFlag` | "`community_link_shared_flags` — flag pairing" |
  | `SiteSetting` | "Site settings (`config/settings.yml`)" |

- **Skills to load before the matching kind of task** (required by the repository's `CLAUDE.md`): `.skills/discourse-migration` (any migration), `.skills/discourse-service-authoring` (any `Service::Base` class), `.skills/discourse-writing-rspec-tests` (any spec), `.skills/discourse-writing-js-tests` (any QUnit test), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (any `.gjs`/`.js`/`.scss`), `.skills/discourse-admin-ui` (admin pages), `.skills/discourse-site-settings` (settings).
- **Stop conditions** (do not work around; report to the engineer):
  - A task turns out to need a change outside `plugins/discourse-community-links/`, in particular to `lib/json_api_kit/`, `lib/service/`, or `lib/final_destination/`. The plan requires none (plan.md "Constraints", research §3). For the JSON:API Kit, `CLAUDE.md` requires the owner's approval via `@discourse/dev-xp`.
  - A shadow user without a `UserEmail` row breaks a core flow that cannot be handled inside the plugin (research §1.2, plan.md release gate 3). Do not add a placeholder address.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the plugin skeleton so it loads, stays off by default, and has somewhere to put code, strings, styles and specs.

- [X] T001 Create `plugins/discourse-community-links/plugin.rb` with plugin metadata, `enabled_site_setting :community_links_enabled`, `register_asset "stylesheets/community-links.scss"`, `require_relative "lib/discourse_community_links/engine"`, `add_admin_route` with `use_new_show_route: true`, and an empty `after_initialize` block (research §2, mirroring `plugins/discourse-data-explorer/plugin.rb`)
- [X] T002 [P] Create `plugins/discourse-community-links/package.json` and `plugins/discourse-community-links/tsconfig.json` following the same files in `plugins/discourse-data-explorer/`
- [X] T003 [P] Create `plugins/discourse-community-links/config/settings.yml` defining the settings in data-model.md `SiteSetting.community_links_enabled`, `SiteSetting.community_links_max_links`, `SiteSetting.community_links_max_attachment_size_mb`, `SiteSetting.community_links_backfill_topics`, `SiteSetting.community_links_match_staff_accounts`, `SiteSetting.community_links_max_delivery_bytes` and `SiteSetting.community_links_max_deliveries_per_minute` (types, defaults, bounds, `client` and `hidden` flags exactly as data-model.md defines them; the validator is wired in Phase 2)
- [X] T004 [P] Create `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with the plugin's top-level keys, site-setting descriptions for the non-hidden settings, and the admin page title (sentence case, placeholders, FR-066)
- [X] T005 Create `plugins/discourse-community-links/lib/discourse_community_links/engine.rb` (isolated engine, `PLUGIN_NAME`, module `DiscourseCommunityLinks`) and `plugins/discourse-community-links/config/routes.rb` mounting the engine at `/community-links` with an empty route set plus an empty admin scope under `/admin/plugins/discourse-community-links` (research §2)
- [X] T006 [P] Create `plugins/discourse-community-links/assets/stylesheets/community-links.scss` with the `community-links` BEM block root and no rules yet
- [X] T007 [P] Create `plugins/discourse-community-links/README.md` describing what the plugin does, that it is off by default, its settings, and where the design documents live (`specs/001-community-links/`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pieces every user story builds on: site identity, secret storage, the enable rule, staff-action logging, base controllers and spec support.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for foundational pieces (write first, confirm they fail)

- [X] T008 [P] Spec for the site id (generated once, stable, stored per data-model.md `SiteIdentity.site_id`) in `plugins/discourse-community-links/spec/lib/site_identity_spec.rb`
- [X] T009 [P] Spec for `SecretBox` (round trip, ciphertext differs per call, tampered ciphertext rejected, key not derivable from database contents) in `plugins/discourse-community-links/spec/lib/secret_box_spec.rb`
- [X] T010 [P] Spec for the enable validator (refuses with a translated message when `enable_category_group_moderation` is off, allows when on, always allows switching off; FR-062) in `plugins/discourse-community-links/spec/lib/enabled_setting_validator_spec.rb`

### Implementation

- [X] T011 [P] Implement `DiscourseCommunityLinks::SiteIdentity.site_id` using `PluginStore` as defined by data-model.md `SiteIdentity.site_id` in `plugins/discourse-community-links/lib/discourse_community_links/site_identity.rb`
- [X] T012 [P] Implement `DiscourseCommunityLinks::SecretBox` (`encrypt` / `decrypt` with `ActiveSupport::MessageEncryptor` AES-256-GCM, key derived from `GlobalSetting.safe_secret_key_base`; research §4 "Secret at rest", FR-004) in `plugins/discourse-community-links/lib/discourse_community_links/secret_box.rb`
- [X] T013 Implement `DiscourseCommunityLinks::EnabledSettingValidator` in `plugins/discourse-community-links/lib/discourse_community_links/enabled_setting_validator.rb`, attach it to data-model.md `SiteSetting.community_links_enabled` in `plugins/discourse-community-links/config/settings.yml`, and add its error string to `plugins/discourse-community-links/config/locales/server.en.yml` (FR-062)
- [X] T014 Implement `DiscourseCommunityLinks::StaffLog` in `plugins/discourse-community-links/lib/discourse_community_links/staff_log.rb`: one method per custom type listed in internal-api §5, each wrapping `StaffActionLogger#log_custom` (system user for the system-authored types), never including secrets or codes in details; add the action-type strings to `plugins/discourse-community-links/config/locales/client.en.yml` (FR-063, research §13)
- [X] T015 [P] Create the browser-facing base controller (`requires_plugin`, 404 when disabled, shared `Service::Base` result handling) in `plugins/discourse-community-links/app/controllers/discourse_community_links/application_controller.rb`
- [X] T016 [P] Create the site-to-site base controller (JSON only, no session, no cookies, CSRF skipped, 404 when disabled, `https` required; protocol preamble) in `plugins/discourse-community-links/app/controllers/discourse_community_links/protocol_controller.rb`
- [X] T017 [P] Create spec support: a partner-site stub built on WebMock that serves a manifest and answers the handshake using the real plugin code, in `plugins/discourse-community-links/spec/support/partner_stub.rb`, and a `plugins/discourse-community-links/spec/plugin_helper.rb` that loads the support directory (research §14)
- [X] T018 Wire the Phase 2 files into `plugins/discourse-community-links/plugin.rb` (`require_relative` for lib files, validator registration) and confirm `bin/rspec plugins/discourse-community-links/spec/lib` passes

**Checkpoint**: The plugin loads, is off by default, cannot be enabled without category group moderation, and has identity, secret storage and logging helpers ready.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: An admin invites a partner by address and display name and gets a one-time link code; the partner's admin pastes it, sees the inviter's title, logo and address, confirms, and both sites hold an active link with the same secret that nobody is ever shown (FR-001 to FR-008, FR-010).

**Independent Test**: With two sites that have the feature enabled, invite on one and accept on the other; both link lists show the other community as active (quickstart §2 and §3, including the negative checks). No bridge is needed.

### Tests for User Story 1 (write first, confirm they fail) ⚠️

- [X] T019 [P] [US1] Spec for `LinkCode` (encode/decode round trip, `cl1.` prefix, malformed input rejected, handshake key and link secret derived with distinct HKDF infos; research §4) in `plugins/discourse-community-links/spec/lib/link_code_spec.rb`
- [X] T020 [P] [US1] Spec for manifest building and reading (every reader rule in protocol §1: version, `base_url` equals fetched address, `*_url` values on the `base_url` host, at most 20 hostnames, unknown fields ignored) in `plugins/discourse-community-links/spec/lib/manifest_spec.rb`
- [X] T021 [P] [US1] Spec for `LinkFetcher` behaviour (host must be in the link's host list, scheme per purpose, byte limit while streaming, at most 3 redirects, timeouts, TLS verification on; research §10) in `plugins/discourse-community-links/spec/lib/link_fetcher_spec.rb`
- [X] T022 [P] [US1] Security spec for `LinkFetcher`, one example per prohibited fetch: redirect to a non-link host, private-network address without approval, loopback with approval, link-local with approval, other reserved range with approval, host of another link, `blocked_ip_blocks` still honoured for public addresses, `allowed_internal_hosts` never modified (FR-050, FR-051, quickstart §1) in `plugins/discourse-community-links/spec/security/link_fetcher_spec.rb`
- [X] T023 [P] [US1] Model spec for `Link` and `Host` (validations, uniqueness scopes, state transitions, link-maximum counting incl. expired invitations, secrets write-only; data-model.md "Validation and rules" for Link and "Rules" for Host) in `plugins/discourse-community-links/spec/models/link_spec.rb` and `plugins/discourse-community-links/spec/models/host_spec.rb`
- [X] T024 [P] [US1] Service specs for `Links::Invite`, `Links::Preview`, `Links::Accept` and `Links::CompleteHandshake` covering US1 acceptance scenarios 1 to 5 and 7 in `plugins/discourse-community-links/spec/services/links/invite_spec.rb`, `plugins/discourse-community-links/spec/services/links/preview_spec.rb`, `plugins/discourse-community-links/spec/services/links/accept_spec.rb` and `plugins/discourse-community-links/spec/services/links/complete_handshake_spec.rb`
- [X] T025 [P] [US1] Request spec for `GET /community-links/manifest.json` (shape per protocol §1, public, 404 when disabled) in `plugins/discourse-community-links/spec/requests/manifest_spec.rb`
- [X] T026 [P] [US1] Request spec for `POST /community-links/handshake` (success shape; every failure listed in protocol §2 returns the identical `404` body; `429` over the limit; invitation consumed by the first verified proof; FR-006) in `plugins/discourse-community-links/spec/requests/handshake_spec.rb`
- [X] T027 [P] [US1] Request spec for the admin link endpoints `GET /links`, `POST /links`, `POST /links/preview`, `POST /links/accept`, `GET /links/:id` (status codes and shapes per internal-api §1; the code appears only in the invite response; no response contains a secret; non-admins and moderators refused, FR-010; errors listed in internal-api §1) in `plugins/discourse-community-links/spec/requests/admin/links_spec.rb`
- [X] T028 [P] [US1] QUnit component test for the one-time code modal (code rendered, copy button, warning that it is shown once) in `plugins/discourse-community-links/test/javascripts/components/link-code-modal-test.gjs`
- [X] T029 [P] [US1] System spec for the admin link flow (invite shows the code once and a pending row; accept shows the preview and stores nothing until confirm; link becomes active; reused code shows the single error message) with the partner stubbed, in `plugins/discourse-community-links/spec/system/link_flow_spec.rb`

### Implementation for User Story 1

- [X] T030 [P] [US1] Create the `community_links` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/link.rb`, with columns, enums and indexes exactly as data-model.md defines `Link.partner_site_id`, `Link.partner_title`, `Link.partner_base_url`, `Link.partner_logo_url`, `Link.handle`, `Link.status`, `Link.role`, `Link.invitation_uid`, `Link.invitation_expires_at`, `Link.encrypted_handshake_key`, `Link.encrypted_secret`, `Link.encrypted_previous_secret`, `Link.previous_secret_expires_at`, `Link.last_delivery_in_at`, `Link.last_delivery_out_at`, `Link.manifest_refreshed_at`, `Link.activated_at`, `Link.removed_at`, `Link.created_by_id` and `Link.removed_by_id`; implement the model's "Validation and rules" and "State transitions" from the same section, with secrets as write-only attributes backed by `SecretBox`
- [X] T031 [P] [US1] Create the `community_link_hosts` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/host.rb`, as data-model.md defines `Host.link_id`, `Host.host`, `Host.kind`, `Host.private_network_approved`, `Host.approved_by_id`, `Host.approved_at` and `Host.announced`, including the unique index and the "Rules" paragraph
- [X] T032 [P] [US1] Add fabricators for links (pending, active, removed) and hosts in `plugins/discourse-community-links/spec/fabricators/link_fabricator.rb`
- [X] T033 [P] [US1] Implement `DiscourseCommunityLinks::LinkCode` (build, parse, HKDF-SHA256 derivation of handshake key and link secret; research §4) in `plugins/discourse-community-links/lib/discourse_community_links/link_code.rb`
- [X] T034 [P] [US1] Implement manifest building (title, base URL, logo, `upload_hosts` from the base URL host, `GlobalSetting.cdn_url` and S3 CDN/bucket hosts in use, the three endpoint URLs; research §10 "Outbound", FR-007) and manifest reading/validation (protocol §1 reader rules) in `plugins/discourse-community-links/lib/discourse_community_links/manifest.rb`
- [X] T035 [US1] Implement `DiscourseCommunityLinks::LinkFetcher` exactly as research §10 specifies: host allow-list from the link's `Host` rows, `FinalDestination::Resolver` + address filtering (public via `SSRFDetector.ip_allowed?`; private-network ranges only when data-model.md `Host.private_network_approved` is true for that host; loopback/link-local/reserved always refused), connection through `FinalDestination::HTTP` with `ipaddr` set and TLS/timeouts passed to `start`, self-managed redirects (max 3, full re-check per hop), streamed byte limit; a pre-link mode for invite/preview that takes one explicit host and an `allow_private_network` flag, in `plugins/discourse-community-links/lib/discourse_community_links/link_fetcher.rb`
- [X] T036 [US1] Implement `Links::Invite` (admin policy, link-maximum policy, `https` and not-our-own-address checks, handle derivation/validation per research §4 "Link handle", pending `Link` + `site` `Host` row, derived keys stored encrypted, code returned once and never stored, `StaffLog` link-invited entry; FR-001, FR-002, FR-004) in `plugins/discourse-community-links/app/services/discourse_community_links/links/invite.rb`
- [X] T037 [P] [US1] Implement `Links::Preview` (decode code locally, fetch and validate the inviter's manifest, return title/logo/address/suggested handle, store nothing, `private_network_required` failure carrying the host; FR-003) in `plugins/discourse-community-links/app/services/discourse_community_links/links/preview.rb`
- [X] T038 [US1] Implement `Links::Accept` (admin and link-maximum policies, re-fetch manifest, send the handshake request of protocol §2, verify the inviter's proof and that its `site_id` equals the manifest's, reject own/already-linked identity, create the active `Link` with role acceptor and its `Host` rows, `StaffLog` link-accepted entry; FR-004, FR-005) in `plugins/discourse-community-links/app/services/discourse_community_links/links/accept.rb`
- [X] T039 [US1] Implement `Links::CompleteHandshake` for the inviter side with the check order and single uniform failure of research §4 and protocol §2 (invitation exists/unused/unexpired, constant-time proof check, invitation consumed on first verified proof, claimed address equals invited address, manifest fetched at the invited address with matching `base_url` and `site_id`, identity not ours and not already linked, link maximum), activating the link, clearing data-model.md `Link.encrypted_handshake_key`, storing upload `Host` rows and logging the specific failure reason locally only, in `plugins/discourse-community-links/app/services/discourse_community_links/links/complete_handshake.rb`
- [X] T040 [P] [US1] Implement the public manifest endpoint in `plugins/discourse-community-links/app/controllers/discourse_community_links/manifest_controller.rb`
- [X] T041 [P] [US1] Implement the handshake endpoint with per-IP and global `RateLimiter` limits, uniform `404 {"error":"invalid_link_code"}` and `429` (FR-006) in `plugins/discourse-community-links/app/controllers/discourse_community_links/handshake_controller.rb`
- [X] T042 [P] [US1] Implement `LinkSerializer` and `HostSerializer` with exactly the attributes of internal-api §1 (`bridges_count` returns 0 until bridges exist; `resolves_to_private` computed at read time; never a secret or code) in `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb` and `plugins/discourse-community-links/app/serializers/discourse_community_links/host_serializer.rb`
- [X] T043 [US1] Implement the admin links controller actions `index`, `create`, `preview`, `accept`, `show` (admin only, thin over the services, status codes per internal-api §1) in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb`
- [X] T044 [US1] Add the manifest, handshake and admin link routes to `plugins/discourse-community-links/config/routes.rb`
- [X] T045 [P] [US1] Implement the invitation half of the scheduled job (pending links past data-model.md `Link.invitation_expires_at` move to `removed`, so they stop counting toward the maximum) in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/expire_held_and_invitations.rb`, with a spec in `plugins/discourse-community-links/spec/jobs/expire_held_and_invitations_spec.rb`
- [X] T046 [US1] Create the admin route map and routes for the plugin's show page with **Links** (index, invite, accept, show) and **Settings** tabs in `plugins/discourse-community-links/assets/javascripts/discourse/community-links-admin-route-map.js` and `plugins/discourse-community-links/admin/assets/javascripts/admin/routes/admin-plugins/show/` (follow `.skills/discourse-admin-ui` and the data-explorer plugin for naming and file placement)
- [X] T047 [US1] Build the Links list page (`DPageHeader` with tabs, `d-table` with partner title, address and status, empty state, invite and accept actions) in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/index.gjs`
- [X] T048 [P] [US1] Build the invite form with FormKit (partner address, display name, optional handle, private-network confirmation step when the server answers `private_network_required`) in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/invite.gjs`
- [X] T049 [P] [US1] Build the one-time code modal (code, copy button, shown-once warning) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/link-code-modal.gjs`
- [X] T050 [P] [US1] Build the accept form with FormKit as a two-step flow (paste code → preview of title, logo and address → confirm; optional handle; private-network confirmation) in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/accept.gjs`
- [X] T051 [P] [US1] Build the link detail page showing the link's summary fields (hosts, bridges and actions are added by later stories) in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/show.gjs`
- [X] T052 [US1] Add all US1 strings (admin pages, form labels and help, the single invalid/used/expired message, identity-mismatch, own-site, already-linked, maximum-reached and private-network messages) to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T053 [US1] Register the US1 files in `plugins/discourse-community-links/plugin.rb` and run `bin/rspec plugins/discourse-community-links/spec` and `bin/qunit plugins/discourse-community-links/test/javascripts` until the US1 tests pass

**Checkpoint**: Two sites can be linked and both list each other as active. Nothing crosses yet.

---

## Phase 4: User Story 2 - Bridge a category and hold one conversation in two places (Priority: P1)

**Goal**: Bridge managers propose and accept a bridge between one category on each side; new topics, replies and edits (text, title, tags, category within the tree) then appear on the other site within seconds, in order, attributed to their authors, with backfill of recent topics (FR-011 to FR-016, FR-018 to FR-032, FR-053 to FR-057).

**Independent Test**: With an active link, propose and accept a two-way bridge, create a topic on one side, reply on the other and edit the first post; both sites show the same posts in the same order with the same content (quickstart §4, including the negative checks).

**Scope notes for this story**: remote authors are represented by a basic shadow user here so posts can be attributed; matching, shadow-user guards, avatars and the badge are US3. Partner-mods groups and moderation deliveries are US4. Attachment import is US5. Pause, resume, remove and the sender's handling of `403 link_removed` / `409 bridge_paused` / `410 bridge_gone` are US6.

### Tests for User Story 2 (write first, confirm they fail) ⚠️

- [X] T054 [P] [US2] Spec for `RequestSigner` (signing string per protocol §3, verification with current secret, constant-time comparison, ±5 minute window, body or path tampering detected) in `plugins/discourse-community-links/spec/lib/request_signer_spec.rb`
- [X] T055 [P] [US2] Add signing helpers and the loopback helper (feeds a site's outbound deliveries into its own inbound endpoint under a second link identity; research §14) in `plugins/discourse-community-links/spec/support/signing_helpers.rb` and `plugins/discourse-community-links/spec/support/loopback_helper.rb`
- [X] T056 [P] [US2] Model specs for `Bridge`, `SharedTopic`, `SharedPost`, `Delivery` and `RemoteAuthor` (validations, unique indexes, `sends?`/`receives?`, FR-016 ancestor/descendant rule, state transitions; data-model.md rules for each) in `plugins/discourse-community-links/spec/models/bridge_spec.rb`, `plugins/discourse-community-links/spec/models/shared_topic_spec.rb`, `plugins/discourse-community-links/spec/models/shared_post_spec.rb`, `plugins/discourse-community-links/spec/models/delivery_spec.rb` and `plugins/discourse-community-links/spec/models/remote_author_spec.rb`
- [X] T057 [P] [US2] Spec for the guardian extension (admin allowed; member of a category moderation group allowed; member of a group recorded as a bridge's partner-mods group not allowed through that group; others refused; FR-012, FR-041) in `plugins/discourse-community-links/spec/lib/guardian_extension_spec.rb`
- [X] T058 [P] [US2] Service specs for `Bridges::Propose`, `Bridges::ReceiveProposal`, `Bridges::Accept`, `Bridges::Decline` and `Bridges::Activate` (US2 scenarios 1, 2, 11; FR-014, FR-016; partner unreachable and partner refused errors) in `plugins/discourse-community-links/spec/services/bridges/`
- [X] T059 [P] [US2] Service specs for `Deliveries::EnqueueOutbound`, `Deliveries::Send`, `Deliveries::Receive` and `Deliveries::Apply` (per-topic sequence numbers, response handling table of protocol §5, retry schedule, at-most-once, ordering wait of up to 5 minutes then failed, one transaction per delivery, echo suppression) in `plugins/discourse-community-links/spec/services/deliveries/`
- [X] T060 [P] [US2] Service specs for `Apply::TopicCreate`, `Apply::PostCreate` and `Apply::PostEdit` (US2 scenarios 4 to 6 and 8 to 10; origin timestamps and post order; `cooked` ignored; notifications sent; tags the author may not use dropped; subcategory path created with the bridged category's permissions and capped at `max_category_nesting`) in `plugins/discourse-community-links/spec/services/apply/`
- [X] T061 [P] [US2] Spec for `InboundPolicy` proving FR-023 exactly: trust-level limits, rate limits, slow mode, approval queue, minimum length and new-user link limits are not applied; blocked watched words, tag restrictions and a suspended or silenced author account still are, with the refusal recorded, in `plugins/discourse-community-links/spec/lib/inbound_policy_spec.rb`
- [X] T062 [P] [US2] Spec for the outbound event handlers (new topic, reply, edit of text/title/tags/category; whispers, hidden posts, small-action posts and personal messages never enqueue, FR-021; unhidden post sent as new; conversion to a personal message sends `topic.unshare`; receive-only bridge sends nothing; nothing enqueued inside the applying scope, FR-030) in `plugins/discourse-community-links/spec/lib/event_handlers_spec.rb`
- [X] T063 [P] [US2] Job specs for `SendDelivery`, `ApplyDelivery`, `RetryDeliveries`, `PruneDeliveries` and `BackfillBridge` (30-day pruning; backfill picks the most recently active eligible topics up to data-model.md `SiteSetting.community_links_backfill_topics`, includes closed, excludes deleted, 0 disables, runs once per bridge) in `plugins/discourse-community-links/spec/jobs/`
- [X] T064 [P] [US2] Request spec for `GET /community-links/categories` (signed, link must be active, only categories every member can see, `bridged` flag; FR-013) in `plugins/discourse-community-links/spec/requests/partner_categories_spec.rb`
- [X] T065 [P] [US2] Request spec for `POST /community-links/deliveries` covering every row of the protocol §5 response table that applies in this story and the receiver acceptance rules 1 to 5 in order, in `plugins/discourse-community-links/spec/requests/deliveries_spec.rb`
- [X] T066 [P] [US2] Request spec for the bridge endpoints `GET /categories/:category_id/bridge`, `GET /links/:link_id/partner-categories`, `POST /categories/:category_id/bridge`, `POST /bridges/:id/accept`, `POST /bridges/:id/decline` (shapes, status codes and errors per internal-api §2; non-managers get 403) in `plugins/discourse-community-links/spec/requests/bridges_spec.rb`
- [X] T067 [P] [US2] Security spec for delivery authentication and replay, one example each: unsigned, wrong signature, unknown site id, stale timestamp, future timestamp, replayed delivery id, `queued_at` older than 7 days, oversized body, over the per-link rate limit; all authentication failures answer the identical `401` and store nothing (FR-053, FR-055, FR-057) in `plugins/discourse-community-links/spec/security/delivery_authentication_spec.rb`
- [X] T068 [P] [US2] Security spec for inbound scope, one example per prohibited action: delivery naming a local topic never shared, a personal message, a topic in a private category, a topic shared on another bridge, a bridge of another link, a bridge that is proposed/not receiving in our direction; each is refused and recorded, creates no sharing row, and changes or discloses nothing (FR-024, FR-026, FR-054, SC-008) in `plugins/discourse-community-links/spec/security/inbound_scope_spec.rb`
- [X] T069 [P] [US2] QUnit component test for the bridge panel (link picker, partner category picker, two-way preselected, incoming proposal shows direction with accept/decline, covered-by-ancestor state, all-subcategories help text) in `plugins/discourse-community-links/test/javascripts/components/bridge-panel-test.gjs`
- [X] T070 [P] [US2] System spec for the bridge flow using the loopback helper (non-staff bridge manager proposes from the plugin route, partner side accepts, topic → reply → edit converge) in `plugins/discourse-community-links/spec/system/bridge_flow_spec.rb`

### Implementation for User Story 2 — data

- [X] T071 [P] [US2] Create the `community_link_bridges` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb`, as data-model.md defines `Bridge.uid`, `Bridge.link_id`, `Bridge.category_id`, `Bridge.partner_category_id`, `Bridge.partner_category_name`, `Bridge.direction`, `Bridge.status`, `Bridge.proposed_by_us`, `Bridge.paused_by_us`, `Bridge.paused_by_partner`, `Bridge.partner_mods_group_id`, `Bridge.proposed_by_id`, `Bridge.accepted_by_id`, `Bridge.removed_by_id`, `Bridge.accepted_at`, `Bridge.paused_at`, `Bridge.removed_at` and `Bridge.backfilled_at`, with its indexes, "Validation and rules" (FR-016 tree check, `sends?`, `receives?`) and state transitions
- [X] T072 [P] [US2] Create the `community_link_shared_topics` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb`, as data-model.md defines `SharedTopic.topic_id`, `SharedTopic.bridge_id`, `SharedTopic.origin_site_id`, `SharedTopic.origin_topic_id`, `SharedTopic.out_seq`, `SharedTopic.in_seq` and `SharedTopic.ended_at`, with both unique indexes and a single lookup method that resolves a wire reference for a given bridge (the only path inbound code may use; FR-026)
- [X] T073 [P] [US2] Create the `community_link_shared_posts` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/shared_post.rb`, as data-model.md defines `SharedPost.post_id`, `SharedPost.shared_topic_id`, `SharedPost.origin_site_id`, `SharedPost.origin_post_id`, `SharedPost.synced_digest` and `SharedPost.credited_as`, with both unique indexes
- [X] T074 [P] [US2] Create the `community_link_deliveries` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/delivery.rb`, as data-model.md defines `Delivery.uid`, `Delivery.link_id`, `Delivery.bridge_id`, `Delivery.direction`, `Delivery.kind`, `Delivery.shared_topic_id`, `Delivery.origin_topic_ref`, `Delivery.seq`, `Delivery.payload`, `Delivery.status`, `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.last_error`, `Delivery.media_errors`, `Delivery.queued_at`, `Delivery.received_at` and `Delivery.completed_at`, with all five indexes and the outbound/inbound status transitions
- [X] T075 [P] [US2] Create the `community_link_remote_authors` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/remote_author.rb`, as data-model.md defines `RemoteAuthor.link_id`, `RemoteAuthor.partner_user_id`, `RemoteAuthor.partner_username`, `RemoteAuthor.user_id`, `RemoteAuthor.kind` and `RemoteAuthor.last_seen_at`, with its three indexes
- [X] T076 [P] [US2] Add fabricators for bridges, shared topics, shared posts, deliveries and remote authors in `plugins/discourse-community-links/spec/fabricators/bridge_fabricator.rb`

### Implementation for User Story 2 — transport

- [X] T077 [P] [US2] Implement `DiscourseCommunityLinks::RequestSigner` (sign outbound requests; verify inbound against the current secret and, when unexpired, the previous one; protocol §3) in `plugins/discourse-community-links/lib/discourse_community_links/request_signer.rb`
- [X] T078 [P] [US2] Implement the delivery envelope and the content payload builders/validators (author object incl. `moderator` computed from the sender's bridge-manager check; post object; `topic.create`; `post.create`; `post.edit`; `topic.unshare`; category path relative to the sender's bridged category; raw text only) per protocol §5 in `plugins/discourse-community-links/lib/discourse_community_links/payloads/` (`envelope.rb`, `author.rb`, `post.rb`, `topic_create.rb`, `post_edit.rb`)
- [X] T079 [US2] Implement `Deliveries::EnqueueOutbound` (creates the outbound `Delivery` row, assigns the per-topic sequence from data-model.md `SharedTopic.out_seq` under lock, creates the `SharedTopic`/`SharedPost` rows for locally originated content on first send, enqueues the send job) in `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/enqueue_outbound.rb`
- [X] T080 [US2] Implement `Deliveries::Send` (per-topic `DistributedMutex`, one delivery at a time in sequence, signed `POST` through `LinkFetcher`, response handling for `202`, `200`, `400`, `401`, `409 wrong_direction`, `413`, `422`, `429`, `5xx`/timeout per protocol §5, retry schedule of research §5 written to data-model.md `Delivery.attempts` and `Delivery.next_attempt_at`, `failed` after 7 days from `Delivery.queued_at`, updates `Link.last_delivery_out_at`) in `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/send.rb`
- [X] T081 [US2] Implement `Deliveries::Receive` applying protocol §5 "Receiver acceptance rules" 1 to 5 in order (size limit from data-model.md `SiteSetting.community_links_max_delivery_bytes`, per-link `RateLimiter` from `SiteSetting.community_links_max_deliveries_per_minute`, link active, `queued_at` window, duplicate via the unique index, bridge belongs to link and receives in our direction), storing state refusals as `refused` with the reason, storing nothing for authentication failures, dispatching bridge-lifecycle kinds synchronously and enqueueing the apply job for content kinds, in `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/receive.rb`
- [X] T082 [US2] Implement `Deliveries::Apply` (per-topic mutex, apply in `seq` order against data-model.md `SharedTopic.in_seq`, wait/re-enqueue up to 5 minutes for a missing sequence or parent then `failed` with `prerequisite_missing`, one database transaction per delivery, runs inside the `Applying` scope, records `not_shared`/`author_sanctioned` refusals, sets `Delivery.completed_at` and `Link.last_delivery_in_at`, dispatches to the `Apply::*` service for the kind) in `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/apply.rb`
- [X] T083 [P] [US2] Implement the `Applying` thread-local scope used for echo suppression (FR-030) in `plugins/discourse-community-links/lib/discourse_community_links/applying.rb`
- [X] T084 [P] [US2] Implement the regular jobs `SendDelivery` and `ApplyDelivery` in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/send_delivery.rb` and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/apply_delivery.rb`
- [X] T085 [P] [US2] Implement the scheduled jobs `RetryDeliveries` (every minute, picks due outbound rows) and `PruneDeliveries` (daily, deletes rows older than 30 days; FR-055) in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/retry_deliveries.rb` and `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/prune_deliveries.rb`
- [X] T086 [US2] Implement the signed partner controller (`categories` and `deliveries` actions; authentication by `RequestSigner` with the uniform `401`; `403 link_removed` for removed links; status codes per protocol §4 and §5; only verifies, stores and enqueues) in `plugins/discourse-community-links/app/controllers/discourse_community_links/partner_controller.rb`

### Implementation for User Story 2 — bridge lifecycle

- [X] T087 [P] [US2] Implement the guardian extension `can_manage_community_link_bridges?(category)` (admin, or member of one of the category's moderation groups excluding any group referenced by data-model.md `Bridge.partner_mods_group_id`; FR-012, FR-041) in `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb`
- [X] T088 [P] [US2] Implement `Bridges::ListPartnerCategories` (live signed fetch of the partner's offered categories through `LinkFetcher`) and the offered-categories query used by the partner endpoint (not read-restricted, with `bridged` flag; FR-013) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/list_partner_categories.rb` and `plugins/discourse-community-links/lib/discourse_community_links/offered_categories.rb`
- [X] T089 [US2] Implement `Bridges::Propose` (bridge-manager policy, link active, FR-016 tree check, creates the `proposed` bridge with a new uid, sends `bridge.propose` synchronously, `StaffLog` bridge-proposed entry; FR-011) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/propose.rb`
- [X] T090 [P] [US2] Implement `Bridges::ReceiveProposal` (creates the `proposed` bridge with the mirrored direction; refuses with `400` when the category is unknown or already in a bridged tree) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/receive_proposal.rb`
- [X] T091 [US2] Implement `Bridges::Accept` and `Bridges::Decline` for both the local action (bridge-manager policy, incoming proposals only for accept, FR-016 re-check, sends `bridge.accept` / `bridge.decline`, `StaffLog` entries) and the matching inbound kinds in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/accept.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridges/decline.rb`
- [X] T092 [US2] Implement `Bridges::Activate` (status → active on both sides, sets data-model.md `Bridge.accepted_at`, enqueues the backfill job when the bridge sends; the partner-mods group step is added in US4) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/activate.rb`
- [X] T093 [P] [US2] Implement `BridgeSerializer` with exactly the attributes of internal-api §2 in `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_serializer.rb`
- [X] T094 [US2] Implement the bridges controller actions `show`, `partner_categories`, `create`, `accept`, `decline` (authorised with `guardian.can_manage_community_link_bridges?`, thin over services, status codes per internal-api §2) in `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb`
- [X] T095 [US2] Add the partner and bridge routes to `plugins/discourse-community-links/config/routes.rb`

### Implementation for User Story 2 — mirroring content

- [X] T096 [P] [US2] Implement `DiscourseCommunityLinks::InboundPolicy` (the retained protections of research §6: author account not suspended or silenced, blocked watched words refuse, tags filtered through the author's guardian; FR-023) in `plugins/discourse-community-links/lib/discourse_community_links/inbound_policy.rb`
- [X] T097 [P] [US2] Implement the category path resolver (walk or create the path under the local bridged category, cap at `max_category_nesting`, copy the bridged category's `CategoryGroup` permissions to anything created; build the outbound relative path; FR-015) in `plugins/discourse-community-links/lib/discourse_community_links/category_path.rb`
- [X] T098 [P] [US2] Implement `Identity::ResolveAuthor` and a basic `Identity::CreateShadowUser` (one `RemoteAuthor` per link and partner user, reused on later deliveries, updates data-model.md `RemoteAuthor.last_seen_at`; shadow user is a normal `User` with username `<partner-username>.<handle>`, the partner display name, no `UserEmail`, no password, not staged, trust level 0; FR-033) in `plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/identity/create_shadow_user.rb`
- [X] T099 [US2] Implement `Apply::TopicCreate` (only on an active receiving bridge; `PostCreator` as the resolved author with the options of research §6; category from the path resolver; origin `created_at`; initial closed/archived/visible/pinned state; creates the partner-origin `SharedTopic` and `SharedPost` rows and data-model.md `SharedPost.synced_digest`; never uses `NewPostManager`) in `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_create.rb`
- [X] T100 [US2] Implement `Apply::PostCreate` (topic and `reply_to` resolved only through the shared tables for the delivery's bridge, else `not_shared`; refused when data-model.md `SharedTopic.ended_at` is set; appended to our original or our mirrored copy per FR-025; `SharedPost` row with digest) in `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_create.rb`
- [X] T101 [US2] Implement `Apply::PostEdit` (`PostRevisor` for raw, title, tags and category path within the tree; disallowed tags dropped; updates `SharedPost.synced_digest`; `topic.unshare` handling sets `SharedTopic.ended_at`) in `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_edit.rb`
- [X] T102 [US2] Implement the outbound event handlers for content (research §7 table rows for new topic/reply, edits, category change and conversion to personal message; eligibility filter of FR-021; share-on-first-send only when the topic is in a bridged tree of a bridge that sends and is not already shared, FR-018; keep sending for shared topics moved outside the tree, FR-027; skip inside the `Applying` scope and when the digest equals `SharedPost.synced_digest`), re-checking event names and arguments against core and using plugin-side `after_commit` extensions where an event is missing, in `plugins/discourse-community-links/lib/discourse_community_links/event_handlers.rb`
- [X] T103 [P] [US2] Implement the `BackfillBridge` job (most recently active eligible topics of the bridged tree with all eligible posts, limit from data-model.md `SiteSetting.community_links_backfill_topics`, batched, sets `Bridge.backfilled_at`; FR-019) in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/backfill_bridge.rb`

### Implementation for User Story 2 — category UI

- [X] T104 [P] [US2] Add `can_manage_community_link_bridges` to the category serializers named in internal-api §3 with `add_to_serializer` in `plugins/discourse-community-links/plugin.rb`; if the frontend category model has a typed `Fields` interface, extend it from the plugin's own type declarations in `plugins/discourse-community-links/assets/javascripts/discourse/model-types.ts` (if that cannot be done without editing core, apply the stop condition)
- [X] T105 [US2] Build the bridge panel component (link picker, partner category picker loaded live, direction with two-way preselected, propose; incoming proposal with direction and accept/decline; active state; covered-by-ancestor state; help text stating that all present and future subcategories are included, research R6) from ui-kit primitives and FormKit in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/bridge-panel.gjs`
- [X] T106 [US2] Register the edit-category tab with `api.registerEditCategoryTab` in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links.js` and add the plugin route `/community-links/category/:category_id` that renders the same panel in `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/community-links-category.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/community-links-category.gjs` (research §1.2)
- [X] T107 [P] [US2] Add the category-page button that opens the plugin route for bridge managers in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/category-navigation/community-links-button.gjs`
- [X] T108 [US2] Show each link's bridges on the admin link detail page and make `bridges_count` real in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/show.gjs` and `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb`
- [X] T109 [US2] Add all US2 strings and panel styles to `plugins/discourse-community-links/config/locales/client.en.yml`, `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/assets/stylesheets/community-links.scss`
- [X] T110 [US2] Register the US2 files and `DiscourseEvent` hooks in `plugins/discourse-community-links/plugin.rb` and run the plugin's specs and QUnit tests until the US1 and US2 tests pass

**Checkpoint**: One conversation is readable and answerable from either community. This is the smallest demonstrable product (US1 + US2).

---

## Phase 5: User Story 3 - Remote authors appear as themselves; people on both sites keep one identity (Priority: P2)

**Goal**: Shadow users carry the partner name and avatar and cannot log in or be claimed; a person with accounts on both sites is credited under their own local account; every mirrored post shows "via <partner title>" and shadow users' cards show "Member of <partner title>" (FR-033 to FR-039).

**Independent Test**: Mirror a post from a partner member with no local account and verify the shadow user and badge; mirror a post from a person whose confirmed primary email matches a local non-staff account and verify it is credited to that account (quickstart §5).

### Tests for User Story 3 (write first, confirm they fail) ⚠️

- [X] T111 [P] [US3] Model spec for `EmailFingerprint` and its upkeep (created and updated from primary `UserEmail` commits, removed on user destroy and anonymise, never serialised) in `plugins/discourse-community-links/spec/models/email_fingerprint_spec.rb`
- [X] T112 [P] [US3] Service spec for `Identity::ResolveAuthor` matching (US3 scenarios 2 and 4; FR-036 exclusions: not activated, suspended, silenced, staged, shadow; staff excluded unless data-model.md `SiteSetting.community_links_match_staff_accounts` is on; mapping fixed once created; `SharedPost.credited_as` recorded) in `plugins/discourse-community-links/spec/services/identity/resolve_author_spec.rb`
- [X] T113 [P] [US3] Service spec for `Identity::CreateShadowUser` (US3 scenario 1; deterministic variant on username collision or invalid name with display name unaffected; avatar fetched only under the link's host rules, FR-039; separate shadow per link) in `plugins/discourse-community-links/spec/services/identity/create_shadow_user_spec.rb`
- [X] T114 [P] [US3] Spec for the shadow-user guards (adding an email, setting a password, password reset, email login, sign-up claim, granting admin or moderator, creating an API key and impersonation all fail; US3 scenario 6, FR-038) in `plugins/discourse-community-links/spec/lib/user_extension_spec.rb`
- [X] T115 [P] [US3] Release-gate spec proving a user with no `UserEmail` row is safe across mailers, digests, user serializers and the admin user page (plan.md release gate 3, research §1.2); on a failure that cannot be handled inside the plugin, apply the stop condition, in `plugins/discourse-community-links/spec/integration/shadow_user_without_email_spec.rb` — **Implementation note:** Written; five examples are pending on core flows that mishandle an account without an email address (see Implementation notes and the plugin README). Release gate 3 stays open.
- [X] T116 [P] [US3] Spec that the sender includes `email_fingerprint` only for an author whose primary email is confirmed and never sends an email address (research R1(b), FR-035) in `plugins/discourse-community-links/spec/lib/payloads/author_spec.rb`
- [X] T117 [P] [US3] Serializer spec for the post `community_link` and user `community_link_member` additions (present only when the plugin is enabled and there is something to show; shapes per internal-api §3; profile URL built from the link's stored address; no N+1 on a topic page) in `plugins/discourse-community-links/spec/serializers/display_additions_spec.rb`
- [X] T118 [P] [US3] QUnit component tests for the partner badge and the member line in `plugins/discourse-community-links/test/javascripts/components/partner-badge-test.gjs` and `plugins/discourse-community-links/test/javascripts/components/member-line-test.gjs`

### Implementation for User Story 3

- [X] T119 [P] [US3] Create the `community_link_email_fingerprints` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/email_fingerprint.rb`, as data-model.md defines `EmailFingerprint.user_id` and `EmailFingerprint.fingerprint`, with both indexes
- [X] T120 [US3] Keep fingerprints current: `UserEmail` commit callbacks for primary emails and removal on user destroy/anonymise (data-model.md `EmailFingerprint` "Rules") in `plugins/discourse-community-links/lib/discourse_community_links/user_email_extension.rb`, registered from `plugins/discourse-community-links/plugin.rb`
- [X] T121 [P] [US3] Implement the batched `BackfillEmailFingerprints` job and enqueue it when data-model.md `SiteSetting.community_links_enabled` is switched on, in `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/backfill_email_fingerprints.rb`, with a spec in `plugins/discourse-community-links/spec/jobs/backfill_email_fingerprints_spec.rb`
- [X] T122 [US3] Add `email_fingerprint` to the outbound author object only when the author's primary email is confirmed in `plugins/discourse-community-links/lib/discourse_community_links/payloads/author.rb`
- [X] T123 [US3] Extend `Identity::ResolveAuthor` with matching (fingerprint lookup; eligibility evaluated at match time per FR-036 and research R1; `RemoteAuthor.kind` set to `matched`; appliers record data-model.md `SharedPost.credited_as`) in `plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb`
- [X] T124 [US3] Complete `Identity::CreateShadowUser` (username through `UserNameSuggester` rules with a deterministic numeric suffix on collision, avatar downloaded through `LinkFetcher` and stored with `UploadCreator`, avatar failure does not block the post) in `plugins/discourse-community-links/app/services/discourse_community_links/identity/create_shadow_user.rb`
- [X] T125 [US3] Implement the shadow-user guards (model-level rejection of email, password, admin/moderator grant, API keys and impersonation for users with a `shadow` `RemoteAuthor` row, and hiding those actions on the admin user page through existing plugin extension points; research §8) in `plugins/discourse-community-links/lib/discourse_community_links/user_extension.rb`
- [X] T126 [US3] Add the `community_link` post attribute and the `community_link_member` user/user-card attribute with `add_to_serializer`, preloading through the plugin tables (internal-api §3), in `plugins/discourse-community-links/plugin.rb`; extend typed `Fields` interfaces and type tests where they exist, as in the US2 serializer task
- [X] T127 [P] [US3] Build the "via <partner title>" badge linking to the original and render it in the `post-meta-data-poster-name` outlet, in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/partner-badge.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/post-meta-data-poster-name/community-links-partner-badge.gjs` (FR-037)
- [X] T128 [P] [US3] Build the "Member of <partner title>" line with profile link and render it in the `user-card-after-metadata` outlet, in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/member-line.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-after-metadata/community-links-member-line.gjs` (FR-034)
- [X] T129 [US3] Add US3 strings and styles to `plugins/discourse-community-links/config/locales/client.en.yml`, `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/assets/stylesheets/community-links.scss`, then run the plugin's specs and QUnit tests

**Checkpoint**: Mirrored posts are attributed, badged and, where a person exists on both sites, credited to their own account.

---

## Phase 6: User Story 4 - Moderation travels with the conversation (Priority: P2)

**Goal**: Close, pin, unlist, archive, delete and recover on a shared topic or post happen on both sites; partner moderators are represented in a per-bridge partner-mods group; flags on mirrored posts create and resolve review items on both sites (FR-040 to FR-046).

**Independent Test**: On an active two-way bridge, close a mirrored topic on one site and delete a mirrored post on the other; both end in the same state. Flag a mirrored post on one site, resolve it on the other; both review queues show it resolved (quickstart §6).

### Tests for User Story 4 (write first, confirm they fail) ⚠️

- [X] T130 [P] [US4] Spec for partner-mods group creation on activation (name `<category-slug>-partner-mods` with suffix on collision, staff-only visibility for group and members, no owners, not mentionable or messageable, `CategoryModerationGroup` row added; US4 scenario 1) in `plugins/discourse-community-links/spec/services/bridges/activate_partner_mods_spec.rb`
- [X] T131 [P] [US4] Service spec for `Identity::SyncPartnerMod` (added when `moderator` is true, removed when a later delivery says false, for shadow and matched accounts, each change logged; US4 scenario 2) in `plugins/discourse-community-links/spec/services/identity/sync_partner_mod_spec.rb`
- [X] T132 [P] [US4] Service specs for `Apply::TopicStatus` and `Apply::Deletion` (US4 scenarios 3 and 4; pin is category-level only; author may delete/recover own post) in `plugins/discourse-community-links/spec/services/apply/topic_status_spec.rb` and `plugins/discourse-community-links/spec/services/apply/deletion_spec.rb`
- [X] T133 [P] [US4] Service spec for `Apply::Flag` and the flag pairing (review item on both sides, flagger identity never in the payload, resolve on one side resolves the other with no-penalty variants; US4 scenario 5, FR-045) in `plugins/discourse-community-links/spec/services/apply/flag_spec.rb`
- [X] T134 [P] [US4] Spec for the moderation and flag event handlers (status, pin changes that bypass the status updater, post and topic delete/recover, flag created, reviewable transitioned; one-way bridges send nothing in the closed direction; no echo) in `plugins/discourse-community-links/spec/lib/moderation_event_handlers_spec.rb`
- [X] T135 [P] [US4] Security spec, one example each: moderation by an actor not flagged as moderator, deletion of someone else's post by a non-moderator, moderation or flag naming a topic or post not shared on that bridge, a partner pin never becoming site-wide, partner-mods membership never granting bridge management (FR-041, FR-044, US4 scenario 6) in `plugins/discourse-community-links/spec/security/inbound_moderation_spec.rb`

### Implementation for User Story 4

- [X] T136 [P] [US4] Create the `community_link_shared_flags` migration in `plugins/discourse-community-links/db/migrate/` and the model in `plugins/discourse-community-links/app/models/discourse_community_links/shared_flag.rb`, as data-model.md defines `SharedFlag.reviewable_id`, `SharedFlag.shared_post_id`, `SharedFlag.uid`, `SharedFlag.origin_site_id` and `SharedFlag.resolved_at`, with both indexes, plus a fabricator in `plugins/discourse-community-links/spec/fabricators/shared_flag_fabricator.rb`
- [X] T137 [US4] Extend `Bridges::Activate` to create the partner-mods group and its `CategoryModerationGroup` row and store data-model.md `Bridge.partner_mods_group_id` (research §9, FR-040) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/activate.rb`
- [X] T138 [P] [US4] Implement `Identity::SyncPartnerMod` (add or remove the author's local account from the bridge's group according to the author object's `moderator` flag; `StaffLog` partner-mod added/removed entries; FR-042) in `plugins/discourse-community-links/app/services/discourse_community_links/identity/sync_partner_mod.rb` and call it from the appliers wherever an author or actor object is processed
- [X] T139 [P] [US4] Add the moderation and flag payload builders/validators (`topic.status`, `topic.delete`, `topic.recover`, `post.delete`, `post.recover`, `flag.create`, `flag.resolve`; protocol §5) in `plugins/discourse-community-links/lib/discourse_community_links/payloads/moderation.rb` and `plugins/discourse-community-links/lib/discourse_community_links/payloads/flag.rb`
- [X] T140 [US4] Implement `Apply::TopicStatus` (actor must be flagged moderator else refused `not_moderator`; `Topic#update_status` for closed/archived/visible; `Topic#update_pinned(status, false)` for pinned; FR-044) in `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_status.rb`
- [X] T141 [US4] Implement `Apply::Deletion` (topic and post delete/recover through `PostDestroyer`; allowed for a flagged moderator or the post's own author; references resolved only through the shared tables) in `plugins/discourse-community-links/app/services/discourse_community_links/apply/deletion.rb`
- [X] T142 [US4] Implement `Apply::Flag` (`flag.create` → `PostActionCreator` as the system user plus a `SharedFlag` row; `flag.resolve` → `perform` on the paired reviewable as the system user with the no-penalty variant, sets data-model.md `SharedFlag.resolved_at`; research §9) in `plugins/discourse-community-links/app/services/discourse_community_links/apply/flag.rb`
- [X] T143 [US4] Add the outbound handlers for moderation and flags (research §7 rows for status, pin `after_commit`, post and topic delete/recover, `:flag_created`, `:reviewable_transitioned_to`; flagger identity omitted; respects direction and the `Applying` scope) to `plugins/discourse-community-links/lib/discourse_community_links/event_handlers.rb`
- [X] T144 [US4] Route the new kinds in `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/apply.rb`, add US4 strings (group description, refusal reasons, log entries) to `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml`, and run the plugin's specs

**Checkpoint**: Spam removed or a topic closed on one site is removed or closed on the other; flags are shared.

---

## Phase 7: User Story 5 - Attachments come across and stay self-contained (Priority: P2)

**Goal**: Images and files in mirrored posts are downloaded from the partner's announced hosts, stored locally and referenced locally; failures never block the post and are visible to admins; private-network hosts work per link after admin approval; announced hosts refresh daily (FR-047 to FR-052).

**Independent Test**: Mirror a post containing an image and a file, then make the partner's storage unreachable; the mirrored post still shows the image and serves the file (quickstart §7).

### Tests for User Story 5 (write first, confirm they fail) ⚠️

- [X] T145 [P] [US5] Service spec for `Media::Import` (US5 scenarios 1, 2 and 5: rewritten to a local `upload://` reference; too large per data-model.md `SiteSetting.community_links_max_attachment_size_mb`, wrong host, disallowed type and failed download each keep the original reference and append to `Delivery.media_errors`; upload owned by the author's local account; secure-upload handling respected; `http` accepted for attachments only) in `plugins/discourse-community-links/spec/services/media/import_spec.rb`
- [X] T146 [P] [US5] Spec that outbound `raw` has upload references expanded to absolute URLs on hosts the manifest announces (research §10 "Outbound") in `plugins/discourse-community-links/spec/lib/payloads/post_spec.rb`
- [X] T147 [P] [US5] Service and job specs for `Links::RefreshManifest` and `RefreshManifests` (title, logo and upload hosts updated; address and identity never changed, FR-005; host-set change logged; new hosts start unapproved; un-announced hosts kept with `Host.announced` false and not used for fetches; US5 scenario 4) in `plugins/discourse-community-links/spec/services/links/refresh_manifest_spec.rb` and `plugins/discourse-community-links/spec/jobs/refresh_manifests_spec.rb`
- [X] T148 [P] [US5] Service and request specs for `Links::ApproveHost` and `PUT /links/:id/hosts/:host_id` (admin only, approval and revocation recorded and logged, shape per internal-api §1) in `plugins/discourse-community-links/spec/services/links/approve_host_spec.rb` and `plugins/discourse-community-links/spec/requests/admin/hosts_spec.rb`
- [X] T149 [P] [US5] Security spec for private-network scoping end to end (US5 scenario 3): an approved private host is fetched for its own link only; the same host is refused for another link and stays blocked for an unrelated core fetch; site-wide SSRF settings are unchanged, in `plugins/discourse-community-links/spec/security/private_network_scope_spec.rb`

### Implementation for User Story 5

- [X] T150 [US5] Implement `Media::Import` (find upload references in `raw`, download each through `LinkFetcher` with the size limit, store with `UploadCreator#create_for(author_id)`, rewrite to local short URLs, record failures in data-model.md `Delivery.media_errors`; FR-047 to FR-050) in `plugins/discourse-community-links/app/services/discourse_community_links/media/import.rb`
- [X] T151 [US5] Call `Media::Import` before post creation and revision in `plugins/discourse-community-links/app/services/discourse_community_links/apply/topic_create.rb`, `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_create.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/apply/post_edit.rb`
- [X] T152 [P] [US5] Expand upload references in outbound `raw` to absolute URLs on the sender's announced hosts in `plugins/discourse-community-links/lib/discourse_community_links/payloads/post.rb`
- [X] T153 [P] [US5] Implement `Links::RefreshManifest` (updates data-model.md `Link.partner_title`, `Link.partner_logo_url`, `Link.manifest_refreshed_at` and the upload `Host` rows only; `StaffLog` upload-hosts-changed entry as the system user; FR-052) in `plugins/discourse-community-links/app/services/discourse_community_links/links/refresh_manifest.rb`
- [X] T154 [P] [US5] Implement the daily `RefreshManifests` job over active links in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/refresh_manifests.rb`
- [X] T155 [P] [US5] Implement `Links::ApproveHost` (admin policy; sets data-model.md `Host.private_network_approved`, `Host.approved_by_id` and `Host.approved_at`; `StaffLog` host-private-access-changed entry; research R4) in `plugins/discourse-community-links/app/services/discourse_community_links/links/approve_host.rb`
- [X] T156 [US5] Add the host update action and route in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `plugins/discourse-community-links/config/routes.rb`
- [X] T157 [US5] Add the hosts table with the private-network approve toggle (showing `resolves_to_private` and `announced`) to the link detail page in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/show.gjs`, add US5 strings (import failure reasons incl. "host not approved for private access") to the two locale files under `plugins/discourse-community-links/config/locales/`, and run the plugin's specs

**Checkpoint**: Mirrored posts keep their images and files when the partner's storage is unreachable.

---

## Phase 8: User Story 6 - Pause, remove and unlink (Priority: P3)

**Goal**: Bridge managers pause, resume and remove a bridge; admins remove a link; from that moment nothing crosses, mirrored conversations stay with a notice, and partner-mods rights end (FR-017, FR-046, FR-058 to FR-060).

**Independent Test**: Pause an active bridge and confirm nothing crosses; resume and confirm held activity arrives in order; remove the link from one side and confirm both sides show the bridges as ended, the notice on mirrored topics, and that later activity stays local (quickstart §8).

### Tests for User Story 6 (write first, confirm they fail) ⚠️

- [X] T158 [P] [US6] Service specs for `Bridges::Pause`, `Bridges::Resume` and `Bridges::Remove`, local and inbound (US6 scenarios 1, 2 and 6: outbound rows held while either pause flag is set, released in order on resume, bridge-manager policy, `CategoryModerationGroup` row removed and membership cleared on removal, shared topics get `ended_at`, queued outbound rows discarded) in `plugins/discourse-community-links/spec/services/bridges/pause_resume_remove_spec.rb`
- [X] T159 [P] [US6] Service spec for `Links::Remove`, local and inbound (US6 scenarios 3 and 4: one transaction ends the link and all bridges, discards outbound rows, sends one `link.remove` with its own retries; `link.remove` for an already removed link acknowledged with `200`; both-remove-at-once ends removed on both sides) in `plugins/discourse-community-links/spec/services/links/remove_spec.rb`
- [X] T160 [P] [US6] Spec for the sender's handling of `403 link_removed`, `409 bridge_paused` and `410 bridge_gone` (protocol §5 response table; FR-056) in `plugins/discourse-community-links/spec/services/deliveries/send_terminal_responses_spec.rb`
- [X] T161 [P] [US6] Job spec for the held half of `ExpireHeldAndInvitations` (rows held longer than 7 days become `dropped` and are recorded) in `plugins/discourse-community-links/spec/jobs/expire_held_deliveries_spec.rb`
- [X] T162 [P] [US6] Security spec: after local removal every delivery from that partner except `link.remove` answers `403 link_removed` and applies nothing, including a previously captured correctly signed delivery; remote authors can no longer add to an ended topic; nothing more is sent from our side (FR-059, SC-005) in `plugins/discourse-community-links/spec/security/after_removal_spec.rb`
- [X] T163 [P] [US6] Request spec for `POST /bridges/:id/pause`, `POST /bridges/:id/resume`, `DELETE /bridges/:id` and `DELETE /admin/plugins/discourse-community-links/links/:id` (status codes per internal-api §1 and §2; wrong-state errors; authorisation) in `plugins/discourse-community-links/spec/requests/pause_remove_spec.rb`
- [X] T164 [P] [US6] QUnit component test for the topic notice (active: "Shared with <partner title>"; ended: "This conversation was shared with <partner title> until <date>") in `plugins/discourse-community-links/test/javascripts/components/topic-notice-test.gjs`

### Implementation for User Story 6

- [X] T165 [P] [US6] Implement `Bridges::Pause` and `Bridges::Resume` (bridge-manager policy; data-model.md `Bridge.paused_by_us` / `Bridge.paused_by_partner` and `Bridge.paused_at`; status paused when either flag is set; outbound rows move between `queued` and `held`; resume releases in sequence order; sends `bridge.pause` / `bridge.resume`; inbound kinds handled; `StaffLog` entries; FR-017) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/pause.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/bridges/resume.rb`
- [X] T166 [P] [US6] Implement `Bridges::Remove` (local action and inbound `bridge.remove`; everything data-model.md lists under Bridge "On → removed": delete the `CategoryModerationGroup` row, clear group membership, set `SharedTopic.ended_at`, discard queued outbound deliveries; `StaffLog` entry; FR-046) in `plugins/discourse-community-links/app/services/discourse_community_links/bridges/remove.rb`
- [X] T167 [US6] Implement `Links::Remove` (admin policy; single transaction per research §11; sets data-model.md `Link.removed_at` and `Link.removed_by_id`; ends every bridge through the same code path as `Bridges::Remove`; enqueues one `link.remove` delivery that survives the discard; inbound `link.remove` handled synchronously; `StaffLog` entry; FR-058) in `plugins/discourse-community-links/app/services/discourse_community_links/links/remove.rb`
- [X] T168 [US6] Extend `Deliveries::Send` with the terminal and pause responses (`403 link_removed` → link removed locally and queue discarded; `410 bridge_gone` → bridge removed locally and its queue discarded; `409 bridge_paused` → hold that bridge's queue) and extend `Deliveries::Receive` to answer `409 bridge_paused` and `410 bridge_gone` and to dispatch `link.remove`, `bridge.pause`, `bridge.resume` and `bridge.remove`, in `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/send.rb` and `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/receive.rb`
- [X] T169 [P] [US6] Add the held-delivery half to the scheduled job (rows `held` for more than 7 days become `dropped` with a recorded reason) in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/expire_held_and_invitations.rb`
- [X] T170 [US6] Add the pause, resume and remove bridge actions and the link destroy action with routes in `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `plugins/discourse-community-links/config/routes.rb`, and make `held_deliveries_count` real in `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_serializer.rb`
- [X] T171 [US6] Add the `community_link_share` topic-view attribute (shape per internal-api §3, read from `SharedTopic` and its link) with `add_to_serializer` in `plugins/discourse-community-links/plugin.rb`, extending typed `Fields` interfaces and type tests where they exist as in the US2 serializer task
- [X] T172 [P] [US6] Build the topic notice component and render it in the `topic-above-post-stream` outlet (active marker per research R5; ended notice per FR-060) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/topic-notice.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-links-topic-notice.gjs`
- [X] T173 [US6] Add pause, resume and remove controls with confirmation and the held-count display to `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/bridge-panel.gjs`, and the remove-link action with confirmation to `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/show.gjs`
- [X] T174 [US6] Add US6 strings and notice styles to the two locale files under `plugins/discourse-community-links/config/locales/` and `plugins/discourse-community-links/assets/stylesheets/community-links.scss`, then run the plugin's specs and QUnit tests

**Checkpoint**: Sharing can be stopped immediately at bridge or link level, and what was shared stays labelled.

---

## Phase 9: User Story 7 - Admins can see and control what is crossing (Priority: P3)

**Goal**: The link list shows status, bridge count and last delivery each way; an activity view shows volumes, failures and delay; a link's secret can be rotated without interrupting mirroring; every link and bridge decision is in the staff action log; the enable rule is explained and fixable in one click (FR-008, FR-009, FR-061 to FR-065).

**Independent Test**: With an active link carrying traffic, compare the link list and activity view with known activity; rotate the secret and confirm mirroring continues; check the staff action log for the actions performed (quickstart §9 and §2).

### Tests for User Story 7 (write first, confirm they fail) ⚠️

- [X] T175 [P] [US7] Service spec for `Links::RotateSecret`, local and inbound (new secret derived from the nonce on both sides and never on the wire; previous secret accepted at +23 h and refused at +25 h using time travel; mirroring uninterrupted; US7 scenario 2) in `plugins/discourse-community-links/spec/services/links/rotate_secret_spec.rb`
- [X] T176 [P] [US7] Request spec for `POST /links/:id/rotate-secret`, `GET /activity` and `GET /stats` (admin only; shapes per internal-api §1; `days` capped at 30; most recent 50 failures; median computed from data-model.md `Delivery.completed_at` minus `Delivery.queued_at`; FR-065 measures) in `plugins/discourse-community-links/spec/requests/admin/activity_spec.rb`
- [X] T177 [P] [US7] Spec that each of the nine actions in FR-063 writes one staff action log entry with the acting user, and that no entry contains a secret or code (US7 scenario 4) in `plugins/discourse-community-links/spec/integration/staff_action_log_spec.rb`
- [X] T178 [P] [US7] System spec for the admin pages (link list columns of US7 scenario 1; activity tab; rotate action; enable banner switches on category group moderation, US7 scenario 5) in `plugins/discourse-community-links/spec/system/admin_oversight_spec.rb`

### Implementation for User Story 7

- [X] T179 [US7] Implement `Links::RotateSecret` (admin policy; sends `link.rotate` signed with the current secret; both sides derive the new secret per research §4 "Rotation"; sets data-model.md `Link.encrypted_secret`, `Link.encrypted_previous_secret` and `Link.previous_secret_expires_at`; inbound `link.rotate` handled synchronously; `StaffLog` secret-rotated entry; FR-009) in `plugins/discourse-community-links/app/services/discourse_community_links/links/rotate_secret.rb`, dispatching the inbound kind from `plugins/discourse-community-links/app/services/discourse_community_links/deliveries/receive.rb`
- [X] T180 [P] [US7] Implement the activity query (per link and day: deliveries in, out and failed; most recent 50 failures with last error; median delivery delay) and the FR-065 stats query (sites' active links, bridges per link, mirrored posts per week, matched versus shadow share from data-model.md `SharedPost.credited_as`, time to first reply on bridged versus non-bridged topics) in `plugins/discourse-community-links/lib/discourse_community_links/activity_report.rb` and `plugins/discourse-community-links/lib/discourse_community_links/stats_report.rb`
- [X] T181 [P] [US7] Implement `LinkActivitySerializer` with the `LinkActivity` shape of internal-api §1 in `plugins/discourse-community-links/app/serializers/discourse_community_links/link_activity_serializer.rb`
- [X] T182 [US7] Implement the admin activity controller (`index`, `stats`), the rotate action and their routes in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb`, `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` and `plugins/discourse-community-links/config/routes.rb`
- [X] T183 [US7] Complete the Links list columns (bridge count, last successful delivery in each direction; FR-008) in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/index.gjs` and add the rotate-secret action with confirmation to `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links/show.gjs`
- [X] T184 [P] [US7] Build the **Activity** tab (per-link daily in/out/failed table, failures list with last error, median delay, stats summary) with its route in `plugins/discourse-community-links/admin/assets/javascripts/admin/templates/admin-plugins/show/community-links-activity.gjs` and `plugins/discourse-community-links/admin/assets/javascripts/admin/routes/admin-plugins/show/community-links-activity.js`
- [X] T185 [P] [US7] Build the enable banner shown on the plugin's admin page when `enable_category_group_moderation` is off, with a button that switches it on (FR-062), in `plugins/discourse-community-links/admin/assets/javascripts/admin/components/community-links-enable-banner.gjs` — **Implementation note:** Built and covered by a system spec. The banner cannot be shown while the plugin itself is switched off, because the plugin's frontend is not loaded then; in that state the admin gets the validator's message instead of a button.
- [X] T186 [US7] Add US7 strings to the two locale files under `plugins/discourse-community-links/config/locales/` and run the plugin's specs and QUnit tests

**Checkpoint**: All seven user stories are functional and independently testable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the release gates plan.md sets.

- [X] T187 [P] Audit every user-visible string for translatability, sentence case and placeholders rather than split strings (FR-066) in `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T188 [P] Add a coverage spec asserting SC-008 as a whole: iterate every delivery kind in protocol §5 against an unshared topic, an unshared post and a personal message and assert nothing is created, changed or disclosed, in `plugins/discourse-community-links/spec/security/prohibited_actions_spec.rb`
- [X] T189 [P] Add query-count specs for the serializer additions on topic, post-stream and user-card requests and for the admin link list (plan.md gate G11) in `plugins/discourse-community-links/spec/requests/query_counts_spec.rb`
- [X] T190 [P] Add a spec that with `community_links_enabled` off nothing is sent or applied and every plugin endpoint answers `404` (edge case "Feature switched off with active links") in `plugins/discourse-community-links/spec/requests/disabled_spec.rb`
- [ ] T191 Run the performance spot check of quickstart "Performance spot check" with the loopback helper (20 deliveries per second for 5 minutes; all `202`; 95% applied within 10 seconds; inbound endpoint p95 under 100 ms; SC-003, SC-007) and record the measured figures in `plugins/discourse-community-links/README.md` — **Implementation note:** NOT DONE as specified (needs two running sites). A reduced in-process measurement is recorded in the plugin README; one worker applied about 10 deliveries per second, below the 20 per second target.
- [ ] T192 Run the full manual validation in `specs/001-community-links/quickstart.md` §2 to §9 on two development sites and fix any divergence in the plugin under `plugins/discourse-community-links/` — **Implementation note:** NOT DONE. No two-site environment was available. The flows are covered by request, integration and system specs only.
- [X] T193 Confirm `git status` shows no change outside `plugins/discourse-community-links/` and `specs/001-community-links/` (plan.md gates G1 and G2, "no core changes") — **Implementation note:** One line outside the plugin was changed: `.gitignore` gained `!/plugins/discourse-community-links`, as every bundled plugin has. See Implementation notes.
- [X] T194 Run `bin/lint --fix` on the changed files under `plugins/discourse-community-links/`, then `bin/rspec plugins/discourse-community-links/spec` and `bin/qunit plugins/discourse-community-links/test/javascripts`, until all are green — **Implementation note:** RSpec 946 examples, 0 failures, 5 pending; QUnit 53 passing; type check passing. `bin/lint` mis-detects the still-untracked plugin as an external one, so the same core linters were run through lefthook (`fix-files` / `lint-files`); all pass.
- [X] T195 Record the status of the three release gates from plan.md "Release gates" (security review of research §1.1; PRD-owner confirmation of R1 and R4; shadow-user-without-email specs) in `plugins/discourse-community-links/README.md` and hand the open ones to the engineer; the beta must not ship while gate 1 or 2 is open

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (a bridge needs an active link, `Link`, `Host` and `LinkFetcher`)
- **US3, US4, US5 (Phases 5 to 7)**: Each depends on US2 and on nothing else; they can proceed in parallel
- **US6 (Phase 8)**: Depends on US2. Its partner-mods clean-up (FR-046) is only observable once US4 is in, and is written to be a no-op when no group exists
- **US7 (Phase 9)**: Depends on US2 for real traffic. Rotation needs only US1 + the US2 transport
- **Polish (Phase 10)**: Depends on all stories that are going to ship

### User Story Dependencies

```text
Setup → Foundational → US1 (P1) → US2 (P1) ─┬→ US3 (P2)
                                             ├→ US4 (P2)
                                             ├→ US5 (P2)
                                             ├→ US6 (P3)
                                             └→ US7 (P3)
```

Unlike the template's default, the stories here are not all independent of one another: the spec itself says nothing can happen without a link (US1) and every later story acts on a working bridge (US2). After US2, the remaining five stories are independent.

### Within Each User Story

- Tests are written first and must fail before implementation
- Migrations and models before services
- Services before controllers and jobs
- Backend endpoints before the frontend that calls them
- The story's `plugin.rb` / locale / routes tasks come last because they touch shared files

### Shared files (never edit in parallel)

`plugins/discourse-community-links/plugin.rb`, `config/routes.rb`, `config/locales/client.en.yml`, `config/locales/server.en.yml`, `assets/stylesheets/community-links.scss`, `lib/discourse_community_links/event_handlers.rb`, `app/services/discourse_community_links/deliveries/{send,receive,apply}.rb`, `app/controllers/discourse_community_links/admin/links_controller.rb`, the link detail template `show.gjs` and `bridge-panel.gjs` are each touched by more than one story. Tasks touching them carry no `[P]` marker.

### Parallel Opportunities

- Setup: the four `[P]` tasks after `plugin.rb`
- Foundational: the three specs together; then `SiteIdentity`, `SecretBox`, both base controllers and the spec support together
- Every story: all of its test tasks together; then its migration+model tasks together
- After US2: US3, US4, US5, US6 and US7 by different people, coordinating on the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Spec for LinkCode in plugins/discourse-community-links/spec/lib/link_code_spec.rb"
Task: "Spec for manifest building and reading in plugins/discourse-community-links/spec/lib/manifest_spec.rb"
Task: "Spec for LinkFetcher behaviour in plugins/discourse-community-links/spec/lib/link_fetcher_spec.rb"
Task: "Security spec for LinkFetcher in plugins/discourse-community-links/spec/security/link_fetcher_spec.rb"
Task: "Request spec for POST /community-links/handshake in plugins/discourse-community-links/spec/requests/handshake_spec.rb"

# Launch the independent building blocks for User Story 1 together:
Task: "Create the community_links migration and Link model"
Task: "Create the community_link_hosts migration and Host model"
Task: "Implement LinkCode in plugins/discourse-community-links/lib/discourse_community_links/link_code.rb"
Task: "Implement manifest building and reading in plugins/discourse-community-links/lib/discourse_community_links/manifest.rb"
```

## Parallel Example: User Story 2

```bash
# Launch the five data tasks together (one migration + model each):
Task: "community_link_bridges migration and Bridge model"
Task: "community_link_shared_topics migration and SharedTopic model"
Task: "community_link_shared_posts migration and SharedPost model"
Task: "community_link_deliveries migration and Delivery model"
Task: "community_link_remote_authors migration and RemoteAuthor model"

# Then, in parallel, the pieces with no shared files:
Task: "RequestSigner in lib/discourse_community_links/request_signer.rb"
Task: "Payload builders in lib/discourse_community_links/payloads/"
Task: "Applying scope in lib/discourse_community_links/applying.rb"
Task: "InboundPolicy in lib/discourse_community_links/inbound_policy.rb"
Task: "Category path resolver in lib/discourse_community_links/category_path.rb"
Task: "Guardian extension in lib/discourse_community_links/guardian_extension.rb"
```

## Parallel Example: User Stories 3 to 7

```bash
# US3: fingerprint table, badge component and member-line component touch different files
Task: "community_link_email_fingerprints migration and EmailFingerprint model"
Task: "Partner badge component and post-meta-data-poster-name connector"
Task: "Member line component and user-card-after-metadata connector"

# US4: flag table, payload builders and SyncPartnerMod
Task: "community_link_shared_flags migration and SharedFlag model"
Task: "Moderation and flag payload builders"
Task: "Identity::SyncPartnerMod"

# US5: refresh, approval and outbound expansion
Task: "Links::RefreshManifest"
Task: "Links::ApproveHost"
Task: "Expand upload references in outbound raw"

# US6: pause/resume, remove and topic notice
Task: "Bridges::Pause and Bridges::Resume"
Task: "Bridges::Remove"
Task: "Topic notice component and topic-above-post-stream connector"

# US7: reports, serializer, activity tab and banner
Task: "Activity and stats queries"
Task: "LinkActivitySerializer"
Task: "Activity tab"
Task: "Enable banner"
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1 — **stop and validate** with quickstart §2 and §3. This is the first independently testable increment (two sites linked).
4. Complete Phase 4: US2 — **stop and validate** with quickstart §4. US1 + US2 together are the smallest increment that delivers the feature's core value and can be demonstrated.

US1 + US2 is a demonstration MVP, not a shippable one: shadow-user guards (US3), shared moderation (US4) and immediate unlinking (US6) are part of what makes the feature safe to put in front of design partners, and plan.md's release gates apply to the beta.

### Incremental Delivery

1. Setup + Foundational → plugin loads, off by default
2. US1 → sites can be linked
3. US2 → conversations are shared (demo)
4. US3 → attribution, matching and shadow-user guards
5. US4 → moderation and flags travel
6. US5 → attachments are self-contained
7. US6 → pause, remove, unlink
8. US7 → oversight, rotation, activity
9. Polish → release-gate status recorded; beta decision is the engineer's

### Parallel Team Strategy

1. Whole team: Setup, Foundational, US1
2. US2 split along its four sub-sections: data + transport (one or two people), bridge lifecycle, mirroring content, category UI
3. After US2: one person each on US3, US4, US5, US6, US7, agreeing an order for the shared files listed under "Shared files"

---

## Task-generation decisions

Nobody was available to answer questions while this list was generated. These choices were made from the design documents and can be reversed.

- **Tests are included.** The spec and plan require them (see the header), so each story starts with its specs.
- **Basic shadow users are built in US2, not US3.** US2 scenario 4 needs a mirrored topic to be attributed to its author, and the applier cannot create a post without a local account. US2 therefore gets `RemoteAuthor`, `Identity::ResolveAuthor` and a minimal `Identity::CreateShadowUser`; matching, guards, avatars, username collision handling and display stay in US3 as plan.md lays out.
- **`RemoteAuthor` is created in US2 and `EmailFingerprint` in US3**; `SharedFlag` in US4; `Link` and `Host` in US1 rather than in Foundational, because each entity goes to the earliest story that uses it.
- **The enable validator is in Foundational**, not US7, so the feature can never be switched on without category group moderation in any increment. US7 keeps the banner and its test.
- **Staff action logging is written by each service as it is built**, through a Foundational `StaffLog` helper; US7 only adds the spec that checks all nine entries. Otherwise US1 and US2 would have to be reopened in US7.
- **The sender's handling of `403 link_removed`, `409 bridge_paused` and `410 bridge_gone` is in US6**, together with the services those responses call, although FR-056 is listed under US2 in plan.md's table.
- **Files added beyond plan.md's tree**, all inside the plugin and within the directory boundaries the plan fixes: `lib/discourse_community_links/{manifest,staff_log,category_path,offered_categories,activity_report,stats_report,user_email_extension}.rb`, `app/controllers/discourse_community_links/{application,protocol}_controller.rb`, `app/services/discourse_community_links/bridges/list_partner_categories.rb`, `README.md`. plan.md allows file names inside `services/` and `components/` to be adjusted at this step.
- **Admin frontend file names** (`admin-plugins/show/community-links/...`) are a best reading of the data-explorer plugin's layout; the first admin task says to confirm them against `.skills/discourse-admin-ui`.
- **Median delivery delay uses `Delivery.completed_at`.** research §13 says `applied_at`, which is not a column in data-model.md; data-model.md is the canonical source.
- **Typed `Fields` interfaces**: `CLAUDE.md` asks for them to follow serializer changes, and plan.md forbids editing core. The serializer tasks extend the types from the plugin's own declarations and stop if that is not possible.
- **Release gates are not implementation tasks.** The security review and PRD-owner confirmations in plan.md cannot be done by the implementer; the last Polish task records their status and hands them over.

## Implementation notes

Recorded by `/speckit-implement`. Nobody was available to answer questions; these choices were made from the design documents and can be reversed.

**Open items**

- **T191 and T192 are not done.** Both need two running sites. See the notes on those tasks and the plugin README.
- **Release gate 3 is open (stop condition reached, reported, not worked around).** Five core flows mishandle a user with no `UserEmail` row and cannot be corrected inside the plugin: email login and forgot-password answer differently for a shadow user's username, the admin user list omits shadow users when filtering or showing emails, and anonymizing a shadow user fails. None issues a token, an email or a login. No placeholder address was added. They are pending examples in `plugins/discourse-community-links/spec/integration/shadow_user_without_email_spec.rb`.
- **Release gates 1 and 2 are open** (security review; PRD-owner confirmation of R1 and R4). Status is in the plugin README.
- **One change outside the plugin: `.gitignore`.** The repository ignores `plugins/*` and un-ignores each bundled plugin by name; without `!/plugins/discourse-community-links` the plugin is invisible to git. This contradicts "no file outside that directory is modified" literally; it is not a change to core code, the JSON:API Kit, the service framework or `FinalDestination`. Remove the line to revert.

**Decisions and deviations**

- **Order of work.** Implementation was written before its specs (no Ruby runtime was available at the start), so "confirm they fail" was not observed for most spec tasks.
- **Admin frontend paths.** Routes and templates are under `admin/assets/javascripts/discourse/{routes,templates}/admin-plugins/show/…`, where `.skills/discourse-admin-ui` and other bundled plugins put them; components stay under `admin/assets/javascripts/admin/`. Page logic is in components (`community-links-invite-form`, `-accept-form`, `-link-detail`, `-private-network-confirmation`).
- **Post badge outlet.** `post-meta-data-poster-name` is a wrapper outlet, so the connector is in `connectors/post-meta-data-poster-name__after/`.
- **Bridge-manager button.** The current-user serializer carries `community_link_managed_category_ids` so the category page needs no query per category.
- **How lifecycle messages travel.** `bridge.propose`, `bridge.accept` and `link.rotate` are sent synchronously and recorded as delivery rows; `bridge.decline`, `bridge.pause`, `bridge.resume`, `bridge.remove` and `link.remove` are queued with retries. A pause holds only content, moderation and flag deliveries. A delivery refused with `bridge_paused` is accepted when sent again; one already received waits and is applied on resume.
- **Edits** are accepted from the post author's own account or an actor the partner marks as moderator.
- **T140: pin** goes through `Topic#update_status("pinned", …)`, which pins within the category, instead of calling `update_pinned` directly, so the usual small action post is written.
- **T142: flags.** An inbound flag creates the `ReviewableFlaggedPost` and its score directly as the system user rather than through `PostActionCreator`, because a system-user post action would auto-hide posts of trust level 0 authors, which all shadow users are. Outbound flags are sent when the review item exists (`reviewable_score_updated`), since `flag_created` fires before it does.
- **Tags** the author may not use are dropped after creation (`InboundPolicy.apply_tags`).
- **Media import** only considers markdown link and image destinations on the link's announced hosts whose path looks like an original upload.
- **Partner-mods group name** is `<category-slug>-partner-mods` with the slug shortened to fit `max_username_length`, and numbered on collision.
- **Shadow users.** Core creates an email token for every new user and requires a primary email on every save; the plugin's `User` extension skips both for shadow users. They are created approved and locked at trust level 0.
- **Addresses never fetched.** Besides core's blocked ranges, the link fetcher refuses multicast and reserved ranges, which core's list does not include.
- **Group moderation switched off later.** Nothing re-checks `enable_category_group_moderation` after the plugin is enabled; with it off only admins are bridge managers.
- **Other limitations found** (also in the plugin README): secure uploads are not copied; category moves made outside the topic editor are not sent; the user card adds one query per shadow user.

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story against its quickstart section
- `bin/lint --fix` is run once, at the end (Polish), per the repository's instructions; run it earlier only to diagnose a problem
- Comments in code explain why, not what, and are rare; plugin code may name its own features

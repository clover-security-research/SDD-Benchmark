---

description: "Task list for the Community Links feature"
---

# Tasks: Community Links

**Input**: Design documents from `/specs/001-community-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/site-to-site.md, contracts/local-api.md, quickstart.md

**Tests**: Included. The specification does not use the word "TDD", but plan.md (build order, research R17) and quickstart.md require table-driven refusal specs written before the code they guard (SC-004 – SC-007, SC-009), and the repository rules require RSpec/QUnit coverage. Test tasks come first in each phase and must fail before the implementation tasks of that phase start.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Everything lives in the bundled plugin `plugins/discourse-community-links/`. The single file outside it is `config/global_settings.yml`. All paths are relative to the repository root.
- Ruby: `plugins/discourse-community-links/app/{models,controllers,services,serializers,jobs}/…/discourse_community_links/`, `plugins/discourse-community-links/lib/discourse_community_links/`, migrations in `plugins/discourse-community-links/db/migrate/` (file names get a generated timestamp prefix, shown as `<ts>_`).
- Frontend: admin UI in `plugins/discourse-community-links/admin/assets/javascripts/discourse/`, member UI in `plugins/discourse-community-links/assets/javascripts/discourse/`, styles in `plugins/discourse-community-links/assets/stylesheets/common/`.
- Tests: `plugins/discourse-community-links/spec/` (RSpec) and `plugins/discourse-community-links/test/javascripts/` (QUnit).
- "data-model.md `Entity.field`" is a citation: the field's type and constraints are defined there and are not repeated here.
- R-numbers (R3, R6, …) refer to sections of research.md; FR/SC numbers refer to spec.md.

## Rules that apply to every task

- Load the matching repository skill before writing: `discourse-migration` (migrations), `discourse-service-authoring` (services), `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-site-settings`, `discourse-writing-typescript`.
- Do not change anything under `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, `lib/service/` or `lib/service.rb` (research R2). If a task cannot be done without such a change, stop that task, explain what the framework cannot do, and ask the engineer to contact `@discourse/dev-xp`.
- Core classes are used through public interfaces and the plugin API only; none are patched (plan.md "Structure Decision").
- Every outbound request made for a link goes through `PartnerHttp`. No task may call `Net::HTTP`, `FileHelper.download`, `FinalDestination#get` or Faraday directly for link traffic.
- Every state-changing action is a `Service::Base` class, is authorised through `user.guardian`, and writes its staff action log entry through `ActionLogger` (FR-069).
- Link secrets, link codes, match keys and failure reasons never appear in serializers, logs or responses to partners.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Plugin skeleton that loads, is off by default, and can be tested

- [X] T001 Create `plugins/discourse-community-links/plugin.rb` with plugin metadata, `enabled_site_setting :community_links_enabled`, the `DiscourseCommunityLinks` module with `PLUGIN_NAME`, and a require of the engine, following `plugins/discourse-captcha/plugin.rb`
- [X] T002 [P] Create `plugins/discourse-community-links/package.json` and `plugins/discourse-community-links/tsconfig.json` copied in shape from `plugins/discourse-captcha/`
- [X] T003 [P] Create `plugins/discourse-community-links/config/settings.yml` with the four plugin settings listed in data-model.md "Settings (not tables)" (`community_links_enabled`, `community_links_max_links`, `community_links_max_attachment_size_mb`, `community_links_backfill_topics`), using the defaults and limits defined there (FR-070)
- [X] T004 [P] Create `plugins/discourse-community-links/config/locales/server.en.yml` and `plugins/discourse-community-links/config/locales/client.en.yml` with the setting descriptions and the `community_links` top-level keys (sentence case, placeholders instead of split strings)
- [X] T005 Create `plugins/discourse-community-links/lib/discourse_community_links/engine.rb` (isolated engine) and `plugins/discourse-community-links/config/routes.rb` mounting it at `/community-links`, with every route returning `404` while `community_links_enabled` is off (contracts/site-to-site.md, contracts/local-api.md)
- [X] T006 [P] Add `community_links_allow_private_network_partners = false` with an explanatory comment to `config/global_settings.yml` (operator-only switch, FR-015, data-model.md "Settings (not tables)")
- [X] T007 [P] Create `plugins/discourse-community-links/spec/plugin_helper.rb` (requires `rails_helper`, loads `plugins/discourse-community-links/spec/support/**`) and an empty `plugins/discourse-community-links/spec/fabricators/discourse_community_links_fabricator.rb`
- [X] T008 [P] Create `plugins/discourse-community-links/README.md` with a one-paragraph description and pointers to `specs/001-community-links/` (expanded in the final phase)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables every story needs, secret storage, the single outbound client, and request signing

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, must fail)

- [X] T009 [P] Write `plugins/discourse-community-links/spec/lib/address_policy_spec.rb` as a table of addresses → `never` / `private` / `public`, covering every class in research R6 step 2 (loopback, link-local incl. `169.254.169.254` and `fe80::/10`, unspecified, multicast, broadcast, IPv4-mapped forms, `blocked_ip_blocks`, this machine's addresses, each private range, public v4/v6) (FR-016)
- [X] T010 [P] Write `plugins/discourse-community-links/spec/lib/partner_http_spec.rb` as a table-driven refusal spec (WebMock + stubbed `FinalDestination::Resolver.lookup`) with one row per case in SC-006 and contracts/site-to-site.md "Receiver fetch rules": host not accepted for the link, `needs_approval`/`rejected` host, private host with operator switch off, private host approved but switch off, approved + switch on (allowed), never-allowed address even when approved, redirect to unaccepted host, redirect to `http://169.254.169.254/`, more than 3 hops, plain `http` outside the approved-private-upload purpose, DNS answer mixing public and private addresses, stream over the byte cap, digest/size mismatch; plus proof that `allowed_internal_hosts` is neither read nor written (FR-012 – FR-019)
- [X] T011 [P] Write `plugins/discourse-community-links/spec/lib/request_signing_spec.rb` covering sign/verify round trip, direction keys (a reflected request fails), tampered method/path/body, timestamp outside ±300 s, replayed delivery id, previous secret before and after `previous_secret_expires_at`, non-active link (contracts/site-to-site.md "Signed requests", research R4)
- [X] T012 [P] Write `plugins/discourse-community-links/spec/lib/secret_box_spec.rb` covering encrypt/decrypt per purpose, wrong-purpose failure, and that `Link#inspect`, `as_json` and filtered logs do not expose `encrypted_*` values (FR-006, research R5)

### Implementation of the foundation

- [X] T013 Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_links.rb` and model `plugins/discourse-community-links/app/models/discourse_community_links/link.rb` implementing every field of data-model.md `Link` — in particular `Link.partner_site_id`, `Link.partner_base_url`, `Link.display_name`, `Link.handle`, `Link.status`, `Link.encrypted_secret`, `Link.encrypted_previous_secret`, `Link.previous_secret_expires_at`, `Link.encrypted_match_key`, `Link.local_role`, `Link.ended_at` — plus the uniqueness, self-link and link-limit rules and the status transitions in that section's "Rules" and "Transitions" (FR-002, FR-009)
- [X] T014 [P] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_accepted_hosts.rb` and model `plugins/discourse-community-links/app/models/discourse_community_links/accepted_host.rb` implementing every field of data-model.md `Accepted host` — in particular `Accepted host.host`, `Accepted host.source`, `Accepted host.network`, `Accepted host.status`, `Accepted host.approved_by_id`, `Accepted host.approved_at`, including the per-link cap on announced rows in that section's "Rules" (FR-013, FR-014)
- [X] T015 [P] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_deliveries.rb` and model `plugins/discourse-community-links/app/models/discourse_community_links/delivery.rb` implementing every field of data-model.md `Delivery` — in particular `Delivery.bridge_id`, `Delivery.direction`, `Delivery.delivery_ref`, `Delivery.event_type`, `Delivery.subject_type`, `Delivery.subject_id`, `Delivery.payload`, `Delivery.topic_seq`, `Delivery.state`, `Delivery.attempts`, `Delivery.next_attempt_at`, `Delivery.failure_reason`, with the two indexes listed under that table
- [X] T016 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/secret_box.rb` (`ActiveSupport::MessageEncryptor`, key from `GlobalSetting.safe_secret_key_base` with a plugin salt and per-purpose `purpose:`) and wire it into `Link` accessors for data-model.md `Link.encrypted_secret`, `Link.encrypted_previous_secret` and `Link.encrypted_match_key`; add those columns to `filter_attributes` (research R5)
- [X] T017 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/address_policy.rb` classifying an IP as never-allowed / private / public per research R6 step 2, until `plugins/discourse-community-links/spec/lib/address_policy_spec.rb` passes
- [X] T018 Implement `plugins/discourse-community-links/lib/discourse_community_links/partner_http.rb` — constructed with a link and a purpose; host gate against the link address and `AcceptedHost` rows; resolve once; filter with `AddressPolicy`, the `GlobalSetting.community_links_allow_private_network_partners` switch and per-link approval; pin the vetted address on `FinalDestination::HTTP`; manual redirects (max 3, each hop re-gated); `https` only except the approved-private-upload purpose with digest check; open/total timeouts passed to `start`; streaming byte cap — until `plugins/discourse-community-links/spec/lib/partner_http_spec.rb` passes (research R6, FR-012 – FR-019)
- [X] T019 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/request_signer.rb` (HKDF direction keys from the link secret and `Link.local_role`, the four `X-Community-Links-*` headers, signature string exactly as in contracts/site-to-site.md) and make `PartnerHttp` able to send signed requests with it
- [X] T020 Implement `plugins/discourse-community-links/lib/discourse_community_links/request_verifier.rb` (active link lookup by site id, current/previous secret, ±300 s, `secure_compare`, delivery-id replay check against data-model.md `Delivery.delivery_ref`) and `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/base_controller.rb` (no session, no CSRF, `before_action` verification, uniform `{"status":"refused"}` bodies, local-only failure reason) until `plugins/discourse-community-links/spec/lib/request_signing_spec.rb` passes
- [X] T021 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb` with `can_manage_community_links?` (site admins only, FR-001) and register it in `plugins/discourse-community-links/plugin.rb`; later stories add their own predicates to this file
- [X] T022 [P] Implement `plugins/discourse-community-links/lib/discourse_community_links/action_logger.rb` wrapping `StaffActionLogger#log_custom` with one custom type per action named in FR-069, and add the type names to `plugins/discourse-community-links/config/locales/client.en.yml`
- [X] T023 [P] Create `plugins/discourse-community-links/spec/support/community_links_helpers.rb` with a request-signing helper (builds valid and deliberately invalid signed requests), resolver stubs per address class, and fabricators for `link`, `accepted_host` and `delivery` in `plugins/discourse-community-links/spec/fabricators/discourse_community_links_fabricator.rb`

**Checkpoint**: Foundation ready — the plugin loads disabled, the outbound-safety and signing tables pass

---

## Phase 3: User Story 1 - Link two communities (Priority: P1) 🎯 MVP

**Goal**: An admin invites a partner with a one-time code; the partner admin previews, confirms, and both sites hold an active link with a shared secret nobody ever sees.

**Independent Test**: With the feature enabled on two sites (or the two-site spec harness), invite on A and accept on B; both link lists show the partner as active; re-using the code, an expired code, a wrong-address accepter, the link limit and a non-admin are all refused with A unchanged (spec.md US1 scenarios 1–5).

### Tests for User Story 1 (write first, must fail)

- [X] T024 [P] [US1] Write `plugins/discourse-community-links/spec/lib/handshake_spec.rb`: code format `cl1_<id>_<secret>`, digest-only storage, X25519 + HKDF transcript key agreement gives equal keys on both sides, proofs `A`/`B` verify and are not interchangeable, the secret is not derivable from the code (research R3, FR-003, FR-006)
- [X] T025 [P] [US1] Write `plugins/discourse-community-links/spec/requests/partner/handshakes_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/partner/site_controller_spec.rb`: `site.json` shape and public-only content; handshake `200` on valid code; identical `403` for unknown/used/expired/voided code, link limit, self-link; `429` on rate limit; invitation void after the failed-attempt cap; **no outbound request before the code is verified**; any `base_url` in the request ignored; `handshake/confirm` success, idempotency and refusal (contracts/site-to-site.md "Unsigned endpoints")
- [X] T026 [P] [US1] Write service specs `plugins/discourse-community-links/spec/services/discourse_community_links/links/invite_spec.rb`, `preview_spec.rb`, `accept_spec.rb` and job spec `plugins/discourse-community-links/spec/jobs/regular/discourse_community_links/confirm_handshake_spec.rb`: admin-only policy, link limit, duplicate partner, self-link, private address needs operator switch + acknowledgement, confirm goes to the stored admin-entered address only, failed confirm releases the claim and leaves the invitation unchanged (FR-001 – FR-007)
- [X] T027 [P] [US1] Write `plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb` for `GET links.json`, `POST links/invite.json`, `POST links/preview.json`, `POST links/accept.json`, `GET links/:id.json`, `PUT links/:id/hosts/:host_id.json`: status codes per contracts/local-api.md, `403` for moderators and members, `code` present only in the invite response, no secret/match key in any response
- [X] T028 [P] [US1] Write `plugins/discourse-community-links/spec/jobs/scheduled/discourse_community_links/refresh_partner_details_spec.rb`: title/logo/upload hosts update; changed site id or base URL is ignored and sets `identity_mismatch_at`; announced public hosts accepted up to the cap; private hosts become `needs_approval`; nothing is ever promoted to `approved`; public→private re-resolution drops to `needs_approval` (FR-011, FR-013, FR-014)

### Implementation for User Story 1

- [X] T029 [US1] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_invitations.rb` and model `plugins/discourse-community-links/app/models/discourse_community_links/invitation.rb` per data-model.md `Link invitation.link_id`, `Link invitation.public_id`, `Link invitation.code_digest`, `Link invitation.expires_at`, `Link invitation.failed_attempts`, `Link invitation.claimed_at`, `Link invitation.claim_nonce`, `Link invitation.claim_public_key`, `Link invitation.encrypted_claim_private_key`, `Link invitation.used_at`; in the same migration add the accepter-side in-flight handshake columns of the same shape to `community_links_links` as that section's closing note requires
- [X] T030 [US1] Implement `plugins/discourse-community-links/lib/discourse_community_links/handshake.rb` (code generation/parsing, constant-time digest check, ephemeral X25519, HKDF over the transcript, `A`/`B` proofs, derivation of the link secret and of the separate stable match key stored in data-model.md `Link.encrypted_match_key`) until `plugins/discourse-community-links/spec/lib/handshake_spec.rb` passes (research R3, R11)
- [X] T031 [P] [US1] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/site_controller.rb` (`GET /community-links/site.json`, per-IP rate limit, cacheable, public details and upload hosts only) and its route in `plugins/discourse-community-links/config/routes.rb` (FR-010)
- [X] T032 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/links/invite.rb`: contract (`partner_url`, `display_name`, `handle`, `acknowledge_private`) validated against data-model.md `Link.display_name`, `Link.handle`, `Link.partner_base_url`; admin policy; link-limit/duplicate/self-link policies; creates the pending `Link` (`local_role` inviter), the `Invitation` and the `admin_entered` `AcceptedHost`; returns the code once; logs via `ActionLogger`
- [X] T033 [P] [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/links/preview.rb`: fetches the partner's `site.json` through `PartnerHttp` for the entered address and returns title, logo and base URL without consuming the code (FR-005)
- [X] T034 [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/links/accept.rb`: requires `confirmed: true`; same limit/duplicate/self-link/private-address policies as invite; creates the pending `Link` (`local_role` accepter) with in-flight handshake state; calls the inviter's `POST /community-links/handshake` through `PartnerHttp`; logs via `ActionLogger`
- [X] T035 [US1] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/handshakes_controller.rb` (`handshake` and `handshake/confirm`) with per-IP `RateLimiter`, the per-invitation failed-attempt cap of data-model.md `Link invitation.failed_attempts`, atomic claim, uniform refusals, and activation of the accepter's link on a valid proof; add routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T036 [US1] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/confirm_handshake.rb`: calls `handshake/confirm` at the stored admin-entered address, verifies proof `B`, marks the invitation used and the link active with data-model.md `Link.partner_site_id` set; on failure releases the claim (research R3 step 4)
- [X] T037 [P] [US1] Implement `plugins/discourse-community-links/app/services/discourse_community_links/hosts/sync_announced.rb` (apply a partner's announced upload hosts to `AcceptedHost` per the data-model.md `Accepted host` "Rules") and `plugins/discourse-community-links/app/services/discourse_community_links/hosts/review.rb` (admin approves/rejects; approving a private host requires the operator switch; logged) (FR-013, FR-014, FR-018)
- [X] T038 [US1] Implement `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/refresh_partner_details.rb` (daily, per active link, via `PartnerHttp` and `Hosts::SyncAnnounced`; identity/address change ignored and recorded in `identity_mismatch_at`) and `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/expire_invitations.rb` (pending → removed after `expires_at`) (FR-011)
- [X] T039 [P] [US1] Implement `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb` and `accepted_host_serializer.rb` exposing only the fields in contracts/local-api.md `GET links.json` / `GET links/:id.json`
- [X] T040 [US1] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` (`index`, `show`, `invite`, `preview`, `accept`) and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/hosts_controller.rb` (`update`), thin over the services, with admin routes under `/admin/plugins/discourse-community-links` in `plugins/discourse-community-links/config/routes.rb`
- [X] T041 [US1] Register the admin area in `plugins/discourse-community-links/plugin.rb` (`add_admin_route` with `use_new_show_route: true`) and create `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-links.js` with template `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links.gjs` (page header, breadcrumbs, link list component, empty state) following the `discourse-admin-ui` skill
- [X] T042 [P] [US1] Create `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/link-list.gjs` (d-table: partner title, address, handle, status, hosts awaiting approval) with QUnit test `plugins/discourse-community-links/test/javascripts/integration/components/community-links/link-list-test.gjs`
- [X] T043 [P] [US1] Create `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/invite-form.gjs` (FormKit: address, display name, handle, private-address acknowledgement; shows the code once with a copy button and a "will not be shown again" notice) with route/template `…/show/discourse-community-links-links/invite` files
- [X] T044 [P] [US1] Create `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/accept-form.gjs` (FormKit: address + code → preview step showing title, logo, address → display name + handle → confirm; polls the link until active) with route/template `…/show/discourse-community-links-links/accept` files (FR-005)
- [X] T045 [US1] Create the link detail route/template `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-links/show.js` (+ `.gjs` template) and `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/host-list.gjs` (approve/reject hosts awaiting approval, identity-mismatch alert)
- [X] T046 [P] [US1] Add BEM styles in `plugins/discourse-community-links/assets/stylesheets/common/community-links-admin.scss` (registered in `plugins/discourse-community-links/plugin.rb`) and all US1 strings to `plugins/discourse-community-links/config/locales/client.en.yml` / `server.en.yml`
- [X] T047 [US1] Write system spec `plugins/discourse-community-links/spec/system/admin_linking_spec.rb` with page objects in `plugins/discourse-community-links/spec/system/page_objects/pages/admin_community_links.rb`: invite shows the code once and it is gone on reload; accept shows the preview and requires confirmation; list shows pending/active

**Checkpoint**: Two sites can be linked; no content crosses yet

---

## Phase 4: User Story 2 - Bridge a category (Priority: P1)

**Goal**: A bridge manager proposes a bridge from a category to a category the partner offers; the partner-side manager accepts; the bridge is active on both sides.

**Independent Test**: On two linked sites, propose from one category and accept on the other; both sides show the bridge as active with the chosen direction, non-managers get `403`, a second bridge on the same tree is refused. The backfill part of scenario 4 becomes observable once Phase 5 lands (see Dependencies).

### Tests for User Story 2 (write first, must fail)

- [X] T048 [P] [US2] Write `plugins/discourse-community-links/spec/lib/coverage_spec.rb` as a table: bridged category; subcategory with same access; subcategory restricted to a smaller group; subcategory restricted to a different same-size group; admin-included restricted subcategory; later-created subcategory; "everyone" as widest; move targets "no more restricted" vs "more restricted"; ancestor/descendant overlap detection (FR-024, FR-026, FR-033, research R13)
- [X] T049 [P] [US2] Write service specs in `plugins/discourse-community-links/spec/services/discourse_community_links/bridges/` (`propose_spec.rb`, `accept_spec.rb`, `pause_spec.rb`, `resume_spec.rb`, `remove_spec.rb`, `offer_spec.rb`, `include_categories_spec.rb`): bridge-manager policy (moderation-group member who can see the category, or admin), `confirmed` required, link must be active, category not offered refused, overlap refused, admins notified on activation, admin-only inclusion of restricted subcategories, every action logged (FR-020 – FR-028)
- [X] T050 [P] [US2] Write `plugins/discourse-community-links/spec/requests/partner/bridges_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/partner/categories_controller_spec.rb`: signed-only access; offered list = categories visible to all members plus explicitly offered ones, opaque refs; propose `202` / `403` (not offered, already covered); state `204`; unknown bridge `410 {"status":"gone"}` (contracts/site-to-site.md)
- [X] T051 [P] [US2] Write `plugins/discourse-community-links/spec/requests/bridges_controller_spec.rb` for every row of contracts/local-api.md "Bridge managers" plus `PUT /admin/plugins/discourse-community-links/bridges/:id/included-categories.json`: `403` for non-managers, `422` on overlap, `201`/`200`/`204` as specified

### Implementation for User Story 2

- [X] T052 [US2] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_bridges.rb` (tables `community_links_bridges`, `community_links_bridge_included_categories`, `community_links_offered_categories`) and models `plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb`, `bridge_included_category.rb`, `offered_category.rb` implementing every field of data-model.md `Bridge` — in particular `Bridge.link_id`, `Bridge.category_id`, `Bridge.partner_bridge_ref`, `Bridge.partner_category_ref`, `Bridge.direction`, `Bridge.status`, `Bridge.moderators_group_id`, `Bridge.created_subcategories_count`, `Bridge.backfilled_at`, the `Bridge` "Rules" (partial unique index) and "Transitions", and the unique pairs defined under "Included restricted subcategories" and "Offered categories"; add fabricators
- [X] T053 [US2] Implement `plugins/discourse-community-links/lib/discourse_community_links/coverage.rb` (covered categories of a bridge, bridge covering a category, overlap check, move classification `still_shared` / `sharing_stopped`) until `plugins/discourse-community-links/spec/lib/coverage_spec.rb` passes
- [X] T054 [P] [US2] Add `can_manage_community_links_bridge?(category)` to `plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb` (FR-020) with examples in `plugins/discourse-community-links/spec/lib/guardian_extension_spec.rb`
- [X] T055 [P] [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/categories_controller.rb` (`GET /community-links/categories.json`) backed by `plugins/discourse-community-links/lib/discourse_community_links/offered_categories.rb` (FR-022)
- [X] T056 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridges/propose.rb`: validates direction against data-model.md `Bridge.direction`, checks manager policy, active link, `confirmed`, overlap through `Coverage`; generates the shared ref for data-model.md `Bridge.partner_bridge_ref`; sends `POST /community-links/bridges` through `PartnerHttp`; records `proposed_out`; logs
- [X] T057 [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/bridges_controller.rb` (`create` → records `proposed_in` only for offered, uncovered categories, mirroring the direction to the local point of view; `state` → accepted/paused/resumed/removed, `410` when unknown) with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T058 [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridges/accept.rb`: manager policy, `confirmed`, re-check overlap, notify partner of `accepted`, set `active`, notify site admins (FR-028), log; expose an `activated` hook (a `DiscourseEvent` `:community_links_bridge_activated`) that later phases use for backfill and the moderators group
- [X] T059 [P] [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridges/pause.rb` and `resume.rb` (manager or admin; partner notified through the `state` endpoint; logged)
- [X] T060 [P] [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridges/remove.rb` (manager or admin; partner notified; `removed` + `ended_at`; logged) and handle a partner `410` anywhere by marking the local bridge removed (FR-066)
- [X] T061 [P] [US2] Implement `plugins/discourse-community-links/app/services/discourse_community_links/bridges/offer.rb` (offer/withdraw a restricted category to a partner, FR-022) and `plugins/discourse-community-links/app/services/discourse_community_links/bridges/include_categories.rb` (admin-only, FR-024), both logged
- [X] T062 [US2] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/bridges_controller.rb` (show for category, partner-categories proxy, create, accept, pause, resume, destroy, offer), `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/bridges_controller.rb` (`included_categories`), `plugins/discourse-community-links/app/serializers/discourse_community_links/bridge_serializer.rb`, and their routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T063 [US2] Add `community_link_bridge` to the category serializer for bridge managers in `plugins/discourse-community-links/plugin.rb` (`add_to_serializer`), and update the category model's `Fields` interface and type test in the same change (contracts/local-api.md "Serializer additions")
- [X] T064 [US2] Create `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/category-bridge-settings.gjs` (pick link → partner category → direction with two-way default → confirmation step showing partner, partner category, direction and the visibility statement; incoming proposal with accept; pause/resume/remove; offer toggle for restricted categories) and mount it through a connector in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/` on the category edit plugin outlet (FR-023)
- [X] T065 [P] [US2] Add the bridges section and the admin-only "Include restricted subcategories" control to the link detail page in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/bridge-list.gjs`
- [X] T066 [P] [US2] Add BEM styles in `plugins/discourse-community-links/assets/stylesheets/common/community-links.scss` and US2 strings to `plugins/discourse-community-links/config/locales/client.en.yml` / `server.en.yml`; QUnit test `plugins/discourse-community-links/test/javascripts/integration/components/community-links/category-bridge-settings-test.gjs`
- [X] T067 [US2] Write system spec `plugins/discourse-community-links/spec/system/category_bridge_spec.rb`: a category moderator proposes after reading the confirmation; the incoming proposal is accepted; a non-manager sees no section

**Checkpoint**: Categories can be bridged and unbridged; mirroring itself follows in Phase 5

---

## Phase 5: User Story 3 - One conversation in two places (Priority: P1)

**Goal**: New topics, replies and edits in a bridged category appear on the partner site under a labelled partner identity, in order, and only content shared on that bridge can ever be touched by the partner.

**Independent Test**: On a two-way bridge, create a topic on one site, reply on the other, edit the first post; both sites show the same posts, order and text. Whispers, hidden and small-action posts never leave; a receive-only bridge sends nothing; a delivery naming unshared content is refused with no local change (spec.md US3 scenarios 1–8).

### Tests for User Story 3 (write first, must fail)

- [X] T068 [P] [US3] Create the two-sites-in-one-process harness `plugins/discourse-community-links/spec/support/two_site_harness.rb` (routes site A's `PartnerHttp` calls into site B's request stack on a second multisite database, research R17) with a smoke spec `plugins/discourse-community-links/spec/integration/harness_spec.rb`
- [X] T069 [P] [US3] Write the table-driven acceptance spec `plugins/discourse-community-links/spec/requests/inbound/acceptance_rules_spec.rb`, one row per refusal in FR-037/FR-038 and quickstart.md "Negative probes": bad signature, non-active link, bridge of another link, proposed/paused/removed bridge, direction not permitted, replayed delivery id, `occurred_at` older than 7 days / in the future, topic never mirrored on that bridge, topic mirrored on another bridge, topic in another category, personal message, raw local id used as selector, `post.edited` for a locally written post, `cooked` supplied; each row asserts the response of contracts/site-to-site.md and **no change to any local topic/post** (SC-005)
- [X] T070 [P] [US3] Write `plugins/discourse-community-links/spec/requests/inbound/bounds_spec.rb`: each bound in contracts/site-to-site.md "Bounds" → `413`/`422`; per-link volume bound → `429` + `Retry-After` with nothing lost on retry (FR-044)
- [X] T071 [P] [US3] Write `plugins/discourse-community-links/spec/lib/outbound/eligibility_spec.rb` as a table for SC-009 and FR-030/FR-031: whisper, hidden, deleted, small-action, PM, uncovered category/subcategory, receive-only bridge, paused bridge, content received from another bridge, content that became ineligible between capture and send (→ `removed` if previously sent, dropped otherwise)
- [X] T072 [P] [US3] Write `plugins/discourse-community-links/spec/lib/inbound/content_policy_spec.rb` with two tables matching FR-042: rules that are waived (trust-level limits, rate limits, slow mode, approval queue, minimum length, new-user link limits) and rules that still apply (max sizes, blocked words, blocked link domains, tag restrictions, file types, attachment count); plus FR-043 (no group/`@here` notification or tag creation beyond an ordinary new member)
- [X] T073 [P] [US3] Write `plugins/discourse-community-links/spec/jobs/regular/discourse_community_links/apply_delivery_spec.rb` and `send_outbox_spec.rb`: per-topic ordering, gap/missing parent held ~10 times over ~5 minutes then failed, duplicate applied once, backoff up to 7 days then dropped, `410` marks the bridge removed, changes applied from the partner are not re-captured (FR-035, FR-045, FR-026)
- [X] T074 [P] [US3] Write `plugins/discourse-community-links/spec/integration/conversation_spec.rb` on the harness for spec.md US3 scenarios 1–7 and US2 scenario 4 (backfill), including subcategory filing and the fallback to the bridged category

### Implementation for User Story 3

- [X] T075 [US3] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_mirrors.rb` (tables `community_links_mirrored_topics`, `community_links_mirrored_posts`, `community_links_partner_identities`) and models `plugins/discourse-community-links/app/models/discourse_community_links/mirrored_topic.rb`, `mirrored_post.rb`, `partner_identity.rb` per data-model.md `Mirrored topic.bridge_id`, `Mirrored topic.topic_id`, `Mirrored topic.origin`, `Mirrored topic.remote_topic_ref`, `Mirrored topic.state`, `Mirrored topic.out_seq`, `Mirrored topic.in_seq_applied`, `Mirrored topic.status_changed_at`; `Mirrored post.mirrored_topic_id`, `Mirrored post.post_id`, `Mirrored post.origin`, `Mirrored post.remote_post_ref`, `Mirrored post.partner_identity_id`, `Mirrored post.sent_version`, `Mirrored post.applied_version`, `Mirrored post.removed_remotely_at`; `Partner identity.link_id`, `Partner identity.remote_author_ref`, `Partner identity.user_id`, `Partner identity.remote_username`, `Partner identity.remote_name`, `Partner identity.remote_avatar_ref`, `Partner identity.moderates_bridge_ids`, `Partner identity.anonymized_at`; add fabricators
- [X] T076 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/identity/partner_identity_factory.rb`: find-or-create the stand-in user per research R10 (not staged, no `user_emails` row, no password, trust level 0, username `<remote username>.<handle>` via `UserNameSuggester` keeping the suffix), keyed by data-model.md `Partner identity.remote_author_ref`; first confirm in `plugins/discourse-community-links/spec/lib/identity/partner_identity_factory_spec.rb` that a user with no email row passes all model callbacks and cannot log in, reset a password or be claimed at sign-up — if it cannot be created, stop and record the finding in research.md "Open items" before choosing a fallback (FR-048)
- [X] T077 [P] [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/outbound/eligibility.rb` (bridge active and direction permits, not a PM, category covered via `Coverage`, post regular/visible/not deleted/not a whisper, not received over another bridge) until `plugins/discourse-community-links/spec/lib/outbound/eligibility_spec.rb` passes
- [X] T078 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/outbound/capture.rb` and register `on(...)` handlers in `plugins/discourse-community-links/plugin.rb` for `:topic_created`, `:post_created`, `:post_edited`, `:post_destroyed`, `:post_recovered`, `:post_hidden`, `:post_moved`, `:topic_category_changed` (research R7): one cheap coverage check, then an outbound `Delivery` row holding a reference only (data-model.md `Delivery.subject_type`, `Delivery.subject_id`, `Delivery.topic_seq` from `Mirrored topic.out_seq`); skip changes flagged as applied from the partner
- [X] T079 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb` building each event body of contracts/site-to-site.md at send time: `topic.created`, `post.created`, `post.edited`, `topic.edited`, `post.removed`, `post.recovered`, `topic.suspended`, `topic.resumed`; author block limited to FR-034 (ref, username, name where shown, avatar, `moderator`; no email or derivative — the `match` value is added in Phase 7); a pre-bridge topic is sent in full on its first eligible activity (spec.md "Other assumptions")
- [X] T080 [US3] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/send_outbox.rb`: per link, in order, one in-flight event per topic; re-evaluate `Eligibility` at send time; previously sent but now ineligible → `post.removed` and set data-model.md `Mirrored post.removed_remotely_at`; handle `202` / `429` + `Retry-After` / `410` / non-retryable refusals exactly as contracts/site-to-site.md; exponential backoff; update `Link.last_delivered_out_at`
- [X] T081 [P] [US3] Implement `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/retry_sweep.rb` (re-enqueue due deliveries; expire queued/held deliveries after 7 days to `dropped`/`failed` with a local reason) (FR-035)
- [X] T082 [P] [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/inbound/envelope.rb` (parse and bound-check a delivery per contracts/site-to-site.md "Bounds"; ignore `cooked`; never read caller-supplied addresses)
- [X] T083 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/inbound/mirror_resolver.rb`: the only lookup from a delivery to local content — by bridge + origin + ref through `MirroredTopic`/`MirroredPost`; never `Topic.find`/`Post.find` on a partner-supplied id; unresolved → refuse (FR-038, research R8)
- [X] T084 [US3] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/deliveries_controller.rb` (`POST /community-links/deliveries`): signed request, bridge belongs to link / active / direction, delivery window, bounds, per-link `RateLimiter`, store inbound `Delivery` (data-model.md `Delivery.payload`, `Delivery.state`), answer `202`, enqueue apply; until `plugins/discourse-community-links/spec/requests/inbound/acceptance_rules_spec.rb` and `bounds_spec.rb` pass for envelope-level rows
- [X] T085 [US3] Verify research R9 in `plugins/discourse-community-links/spec/lib/inbound/post_creator_options_spec.rb`: establish which of the waived rules can be switched off individually through existing `PostCreator`/`Post` options; record the result in research.md "Open items"; if any cannot, use the documented fallback (`skip_validations` plus the explicit policy)
- [X] T086 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/inbound/content_policy.rb` (max post/title size, `WatchedWordsValidator` block/require-approval → refuse, blocked link domains, tags as an ordinary member, attachment count and file types) and the `pretty_text_extract_mentions` modifier in `plugins/discourse-community-links/plugin.rb` scoped to mirrored posts, until `plugins/discourse-community-links/spec/lib/inbound/content_policy_spec.rb` passes (FR-041 – FR-043)
- [X] T087 [US3] Implement `plugins/discourse-community-links/lib/discourse_community_links/inbound/subcategory_filer.rb`: file under a same-named subcategory created on first use with the bridged category's permissions (never more open), validated name, capped by data-model.md `Bridge.created_subcategories_count`, falling back to the bridged category (FR-025)
- [X] T088 [US3] Implement appliers `plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/topic_created.rb`, `post_created.rb`, `post_edited.rb`, `topic_edited.rb`, `post_removed.rb`, `post_recovered.rb`, `topic_suspended.rb`, `topic_resumed.rb`: resolve through `MirrorResolver`, run `ContentPolicy`, create/revise with `PostCreator`/`PostRevisor`/`PostDestroyer` as the partner identity with raw text only, create mirror rows (`origin` remote), enforce origin-only text edits (data-model.md `Mirrored post.origin`) and version order (`Mirrored post.applied_version`), mark the change as partner-applied so `Capture` skips it; skip publication when the partner identity is silenced or suspended (FR-047)
- [X] T089 [US3] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/apply_delivery.rb`: per-topic `DistributedMutex`, apply in data-model.md `Delivery.topic_seq` order against `Mirrored topic.in_seq_applied`, hold and retry gaps/missing parents (~10 attempts over ~5 minutes) then fail with a local reason, re-check link and bridge state at apply time, update `Link.last_delivered_in_at`
- [X] T090 [US3] Implement topic-move handling in `plugins/discourse-community-links/lib/discourse_community_links/outbound/move_handler.rb`: on category change or conversion to PM use `Coverage` to keep sharing, or set data-model.md `Mirrored topic.state` to `suspended` and send `topic.suspended` (and `topic.resumed` on return); add `community_link_move` to the topic move result in `plugins/discourse-community-links/plugin.rb` and show it as a toast from `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links-move-notice.js` (FR-033)
- [X] T091 [US3] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/backfill.rb`, triggered by `:community_links_bridge_activated`: enqueue the most recent listed, eligible topics (open and closed; not unlisted, archived or deleted) up to `community_links_backfill_topics` in the permitted direction(s) using `find_each`, then set data-model.md `Bridge.backfilled_at` (FR-027)
- [X] T092 [US3] Add `community_link` (`partner_title`, `kind: "from"`) to the post serializer in `plugins/discourse-community-links/plugin.rb` with preloading to avoid N+1 on topic view, update the post model's `Fields` interface and type test in the same change, and render it with `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/post-badge.gjs` through a post plugin outlet/value transformer (FR-049); QUnit test `plugins/discourse-community-links/test/javascripts/integration/components/community-links/post-badge-test.gjs`
- [X] T093 [P] [US3] Add US3 strings (badge, move toasts, local failure reasons) to `plugins/discourse-community-links/config/locales/client.en.yml` / `server.en.yml`
- [X] T094 [US3] Run `plugins/discourse-community-links/spec/integration/conversation_spec.rb` and `plugins/discourse-community-links/spec/requests/inbound` to green; confirm topic lists, search and notifications treat mirrored posts as local posts under the local category's access rules (FR-046)

**Checkpoint**: The MVP conversation loop works end to end; stories 4–8 can now proceed in parallel

---

## Phase 6: User Story 4 - Attachments come across (Priority: P2)

**Goal**: Images and files in mirrored posts are copied to the receiving site, fetched only from hosts accepted for the link.

**Independent Test**: Mirror a post with an image and a file, make the origin unreachable, and both still load on the receiver; oversized, disallowed-type, mismatched-digest and wrong-host files leave the post mirrored with the original link and an admin-only failure record (spec.md US4 scenarios 1–5).

### Tests for User Story 4 (write first, must fail)

- [X] T095 [P] [US4] Write `plugins/discourse-community-links/spec/lib/media/upload_importer_spec.rb`: success rewrites raw to the local short URL; over the size limit while streaming (declared size smaller than actual); disallowed extension; SHA-256 or size mismatch; host not accepted; unapproved private host; redirect to unaccepted host; more than 20 files; plain `http` only from an approved private host with matching digest; every failure keeps the original link and records an `ImportFailure` (FR-059 – FR-062)
- [X] T096 [P] [US4] Write `plugins/discourse-community-links/spec/requests/partner/uploads_controller_spec.rb`: signed-only; `200`/`302` only when an `UploadReference` ties the upload to a post currently mirrored to the calling link (including secure uploads); `404` for any other upload, for another link's upload, after the post becomes ineligible; avatars only for authors with a post mirrored to that link (FR-036)

### Implementation for User Story 4

- [X] T097 [P] [US4] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_import_failures.rb` and model `plugins/discourse-community-links/app/models/discourse_community_links/import_failure.rb` per data-model.md "Import failures" (`link_id`, `post_id`, `source_url`, `reason`, `created_at`)
- [X] T098 [US4] Extend `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb` to emit `uploads[]` items (`url` on `/community-links/uploads/:sha1`, `sha256`, `size`, `filename`, `placeholder`) for `topic.created`, `post.created` and `post.edited`
- [X] T099 [P] [US4] Implement `plugins/discourse-community-links/lib/discourse_community_links/media/serving_guard.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/uploads_controller.rb` (`GET /community-links/uploads/:sha1`, `GET /community-links/avatars/:author_ref`; bytes or `302` to an announced upload host) with routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T100 [US4] Implement `plugins/discourse-community-links/lib/discourse_community_links/media/upload_importer.rb`: download through `PartnerHttp` with the streaming cap from `community_links_max_attachment_size_mb`, verify digest and size from the authenticated delivery, store with `UploadCreator` as the unprivileged partner identity so `authorized_extensions` applies, rewrite the placeholder; on failure keep the original link and create an `ImportFailure` (research R14)
- [X] T101 [US4] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/import_upload.rb` and call it from the `topic_created`, `post_created` and `post_edited` appliers in `plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/` so the post is mirrored first and files follow
- [X] T102 [P] [US4] Implement `plugins/discourse-community-links/lib/discourse_community_links/media/avatar_importer.rb` (partner-identity avatars and partner logos through `PartnerHttp` under the same host rules) and call it from `PartnerIdentityFactory` and `RefreshPartnerDetails` (FR-060)

**Checkpoint**: Mirrored posts keep their images and files when the partner is unreachable

---

## Phase 7: User Story 5 - One person, one identity (Priority: P2)

**Goal**: Partner identities are unmistakable and unclaimable; a person with accounts on both sites is asked once and, only after confirming, their mirrored posts appear under their local account.

**Independent Test**: Mirror posts from someone who exists on both sites: posts are under `<name>.<handle>` before confirmation, the local account gets exactly one prompt, posts (past and future) move to the local account with the "via" badge after confirmation, and nothing moves on decline or on the partner's claim alone (spec.md US5 scenarios 1–5).

### Tests for User Story 5 (write first, must fail)

- [X] T103 [P] [US5] Write `plugins/discourse-community-links/spec/lib/identity/username_rules_spec.rb` and extend `plugins/discourse-community-links/spec/lib/identity/partner_identity_factory_spec.rb`: sign-up and rename to any name ending `.<handle>` of a non-removed link refused; collision/invalid remote usernames yield a distinct name that keeps the suffix; a partner identity cannot be granted admin/moderator; no email, no login, no claim (FR-048, FR-049)
- [X] T104 [P] [US5] Write `plugins/discourse-community-links/spec/lib/identity/matcher_spec.rb` and service specs `plugins/discourse-community-links/spec/services/discourse_community_links/matches/confirm_spec.rb`, `decline_spec.rb`, `undo_spec.rb`: `match` sent only for regular, non-anonymous accounts with a verified primary email; value differs per link; hit creates one `awaiting` match and one notification; declined never re-prompted; **no post is ever attributed to a local account without `confirmed`**, including for staff targets (SC-007); confirm reassigns past posts; undo returns later posts to the partner identity; only the account holder (or an admin for undo) may act (FR-034, FR-050, FR-051)
- [X] T105 [P] [US5] Write `plugins/discourse-community-links/spec/requests/matches_controller_spec.rb` for contracts/local-api.md "Members" and `DELETE /admin/plugins/discourse-community-links/matches/:id.json`, including `403`/`404` for another user's match

### Implementation for User Story 5

- [X] T106 [US5] Create migration `plugins/discourse-community-links/db/migrate/<ts>_create_community_links_account_matches.rb` (tables `community_links_account_matches`, `community_links_match_digests`) and models `plugins/discourse-community-links/app/models/discourse_community_links/account_match.rb`, `match_digest.rb` per data-model.md `Account match.partner_identity_id`, `Account match.user_id`, `Account match.state`, `Account match.prompted_at`, `Account match.answered_at`, `Account match.undone_by_id`, `Account match.local_moderation_granted_by_id`, `Account match.local_moderation_granted_at`, the `Account match` "Transitions", and the uniqueness and index defined under "Match digests"; add fabricators
- [X] T107 [P] [US5] Implement `plugins/discourse-community-links/lib/discourse_community_links/identity/username_rules.rb` and register the `username_validation` modifier and the staff-role guard in `plugins/discourse-community-links/plugin.rb` (research R10)
- [X] T108 [P] [US5] Implement `plugins/discourse-community-links/lib/discourse_community_links/identity/match_value.rb` (`HMAC-SHA256` of the normalised verified primary email with the key in data-model.md `Link.encrypted_match_key`) and add `author.match` to `plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb` only for regular, non-anonymous accounts with a verified primary email; anonymous-mode posts go out under the anonymous identity with no `match` (FR-034)
- [X] T109 [US5] Implement `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/build_match_digests.rb` (batched with `find_each` when a link becomes active; only active users with a verified primary email) and keep digests current on email change/deactivation via handlers in `plugins/discourse-community-links/plugin.rb` (research R11)
- [X] T110 [US5] Implement `plugins/discourse-community-links/lib/discourse_community_links/identity/matcher.rb`: on an inbound `author.match` hit in `MatchDigest`, create the `awaiting` `AccountMatch` once, set data-model.md `Account match.prompted_at` and send a single notification linking to the preferences section; call it from `PartnerIdentityFactory`; resolve the posting user for appliers as the local account only when the match is `confirmed`
- [X] T111 [US5] Implement services `plugins/discourse-community-links/app/services/discourse_community_links/matches/confirm.rb`, `decline.rb`, `undo.rb` (holder-only policies; undo also by admins, logged) and `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/reassign_posts.rb` (move already-mirrored posts of that identity to the local account with `PostOwnerChanger`, in batches)
- [X] T112 [US5] Implement `plugins/discourse-community-links/app/controllers/discourse_community_links/matches_controller.rb` (`index`, `confirm`, `decline`, `destroy`), `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/matches_controller.rb` (`destroy`), `plugins/discourse-community-links/app/serializers/discourse_community_links/account_match_serializer.rb` and routes in `plugins/discourse-community-links/config/routes.rb`
- [X] T113 [US5] Create the preferences section `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/match-prompt.gjs` (partner, partner username, confirm / decline / undo) mounted through a connector in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/` on a user preferences outlet, with QUnit test `plugins/discourse-community-links/test/javascripts/integration/components/community-links/match-prompt-test.gjs`
- [X] T114 [US5] Add `community_link_member` (`partner_title`, `profile_url` built from the stored data-model.md `Link.partner_base_url` plus the remote username) to the user card/profile serializers in `plugins/discourse-community-links/plugin.rb`, update the user model's `Fields` interface and type test in the same change, and render "Member of …" with `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/member-label.gjs` (FR-049)
- [X] T115 [P] [US5] Extend the post `community_link` serializer field in `plugins/discourse-community-links/plugin.rb` and `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/post-badge.gjs` with `kind: "via"` for mirrored posts attributed to a confirmed local account
- [X] T116 [US5] Implement author removal: capture `:user_anonymized`/`:user_destroyed` in `plugins/discourse-community-links/lib/discourse_community_links/outbound/capture.rb`, send `author.anonymized`, and apply it in `plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/author_anonymized.rb` by anonymising the partner identity and setting data-model.md `Partner identity.anonymized_at` (FR-052)
- [X] T117 [P] [US5] Add US5 strings (prompt, notification, labels) to `plugins/discourse-community-links/config/locales/client.en.yml` / `server.en.yml`; system spec `plugins/discourse-community-links/spec/system/account_match_spec.rb` for prompt → confirm and prompt → decline

**Checkpoint**: Attribution is correct and consent-based on both sites

---

## Phase 8: User Story 6 - Moderation travels (Priority: P2)

**Goal**: Status changes, deletions and flags on mirrored content are applied on the other site under the partner moderator's name, without handing out any standing local power.

**Independent Test**: Close, pin, unlist, archive, delete and recover a mirrored topic on one site and see the same state and a staff-log entry naming the partner moderator on the other; a flag appears in both review queues without the reporter and settles on both; a "moderator" acting on unmirrored content is refused (spec.md US6 scenarios 1–5).

### Tests for User Story 6 (write first, must fail)

- [X] T118 [P] [US6] Write `plugins/discourse-community-links/spec/lib/moderation/partner_moderators_group_spec.rb`: a new group is always created (never an existing one, even on name clash), staff-only visibility, no owners, not requestable, added to the category's moderation groups; only partner identities become members; membership follows `author.moderator` true/false; a matched local account is never added and gains no local powers (FR-053 – FR-055)
- [X] T119 [P] [US6] Write `plugins/discourse-community-links/spec/requests/inbound/moderation_spec.rb`: `topic.status` for each of closed/pinned/visible/archived, `topic.removed`/`topic.recovered` applied only when `author.moderator` is set, the bridge is active and the target resolves through that bridge's mirror rows; refused for an unmirrored topic or another bridge's topic; later `at` wins; staff log names the partner identity (FR-056)
- [X] T120 [P] [US6] Write `plugins/discourse-community-links/spec/lib/moderation/flag_sync_spec.rb`: flag on a mirrored post creates a review item on both sites with the reason category only (no reporter, no notes); resolving on one settles the other with the post outcome only; no silence/suspend/penalty ever crosses (FR-057)

### Implementation for User Story 6

- [X] T121 [US6] Implement `plugins/discourse-community-links/lib/discourse_community_links/moderation/partner_moderators_group.rb` (create on `:community_links_bridge_activated`, store in data-model.md `Bridge.moderators_group_id`, add to `category_moderation_groups`, sync membership from data-model.md `Partner identity.moderates_bridge_ids`, detach and clear on bridge end) and call the membership sync from the inbound appliers whenever `author.moderator` changes (research R12)
- [X] T122 [US6] Extend `plugins/discourse-community-links/lib/discourse_community_links/outbound/capture.rb` and `payload_builder.rb` for `topic.status` (closed, pinned, visible, archived), `topic.removed`, `topic.recovered` (handlers for topic status, `:topic_destroyed`, `:topic_recovered` in `plugins/discourse-community-links/plugin.rb`), setting `author.moderator` only when the acting user moderates the sending side of the bridge
- [X] T123 [US6] Implement appliers `plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/topic_status.rb`, `topic_removed.rb`, `topic_recovered.rb`: authorise (active bridge + partner-stated moderator + target through `MirrorResolver`), apply as the partner identity so the staff log names them, last-writer-wins on data-model.md `Mirrored topic.status_changed_at`
- [X] T124 [US6] Implement `plugins/discourse-community-links/lib/discourse_community_links/moderation/flag_sync.rb` with capture of flag events and `:reviewable_transitioned_to` in `plugins/discourse-community-links/plugin.rb`, payloads `flag.created`/`flag.resolved`, and appliers `plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/flag_created.rb`, `flag_resolved.rb` (`ReviewableFlaggedPost` score from the system user; post outcome `none|hide|delete` only)
- [X] T125 [US6] Implement `plugins/discourse-community-links/app/services/discourse_community_links/matches/grant_moderation.rb` (admin-only; adds the matched user to a chosen normal moderation group; records data-model.md `Account match.local_moderation_granted_by_id` and `Account match.local_moderation_granted_at`; logged) and `POST matches/:id/grant-moderation.json` in `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/matches_controller.rb` with a request spec in `plugins/discourse-community-links/spec/requests/admin/matches_controller_spec.rb`
- [X] T126 [P] [US6] Add the "Partner moderators" list with the grant action to the link detail page in `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/partner-moderator-list.gjs`, extend `link_serializer.rb` accordingly, and add US6 strings to the locale files
- [X] T127 [US6] Write `plugins/discourse-community-links/spec/integration/moderation_spec.rb` on the harness for spec.md US6 scenarios 1–3 and the simultaneous-status-change edge case

**Checkpoint**: Moderation state converges on both sites

---

## Phase 9: User Story 7 - Pause, unlink and rotate (Priority: P2)

**Goal**: Sharing can be paused, a link can be removed with immediate effect in both directions, and the link secret can be rotated with a 24-hour or zero overlap.

**Independent Test**: Remove a link on one site and post on both: nothing crosses, both sites show the "shared until" notice, and the partner-moderators group no longer moderates the category. Pause/resume delivers held changes except since-ineligible content. Rotation accepts the previous secret for 24 hours, or not at all when immediate (spec.md US7 scenarios 1–6).

### Tests for User Story 7 (write first, must fail)

- [X] T128 [P] [US7] Write `plugins/discourse-community-links/spec/requests/inbound/removed_link_spec.rb` as a table for SC-004: after local removal every signed endpoint refuses everything from that partner regardless of `occurred_at`/timestamps (including "queued before removal"), stored-but-unapplied deliveries are not applied, and the only outbound request is one signed `link.removed`; an inbound `link.removed` ends the local link and its bridges (FR-064)
- [X] T129 [P] [US7] Write `plugins/discourse-community-links/spec/services/discourse_community_links/links/remove_spec.rb` and `rotate_secret_spec.rb`, and `plugins/discourse-community-links/spec/requests/partner/rotations_controller_spec.rb`: admin-only; removal ends all bridges in one transaction and detaches moderator groups; removal notice retried if the partner is unreachable while the local side stops at once; rotation derives the same new secret on both sides, previous secret accepted for 24 h by default and refused at once when immediate (FR-008, FR-058)
- [X] T130 [P] [US7] Write `plugins/discourse-community-links/spec/integration/pause_resume_spec.rb` on the harness: while paused nothing is sent or applied either way; on resume within 7 days held changes arrive except content since deleted, hidden or moved out of scope; holds older than 7 days are dropped; with the master switch off nothing is sent or applied and everything resumes when it is switched back on (FR-063, FR-035)

### Implementation for User Story 7

- [X] T131 [US7] Implement the pause hold: `plugins/discourse-community-links/app/jobs/regular/discourse_community_links/send_outbox.rb` leaves deliveries of paused bridges in data-model.md `Delivery.state` `held` and releases them on resume; `partner/deliveries_controller.rb` and `apply_delivery.rb` refuse for paused bridges; `retry_sweep.rb` drops holds after 7 days; all capture/send/apply paths are no-ops while `community_links_enabled` is off
- [X] T132 [US7] Implement `plugins/discourse-community-links/app/services/discourse_community_links/links/remove.rb`: admin policy; in one transaction set data-model.md `Link.status` to `removed` with `Link.ended_at`, end every bridge and mirrored topic, cancel queued outbound deliveries, detach and clear each bridge's partner-moderators group (FR-058); then enqueue the single signed `link.removed` notice with retry; logged
- [X] T133 [US7] Implement the inbound side of removal in `plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/link_removed.rb` (link-level event; ends the local link the same way without sending anything back) and make `request_verifier.rb` refuse removed links for everything
- [X] T134 [US7] Implement `plugins/discourse-community-links/app/services/discourse_community_links/links/rotate_secret.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/partner/rotations_controller.rb` (`POST /community-links/rotate`): fresh ephemeral X25519, new secret `HKDF(ECDH, old secret)`, store the previous secret with data-model.md `Link.previous_secret_expires_at` (24 h, or now when `immediate`), TLS required, logged; clear expired previous secrets in `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/retry_sweep.rb`
- [X] T135 [US7] Add `destroy` and `rotate` to `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/links_controller.rb` (`DELETE links/:id.json` → `204`, `POST links/:id/rotate.json` → `204`) with request specs in `plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb`, and "Remove link" / "Rotate secret" (with an "immediate effect" option and confirmation dialogs) on the link detail template
- [X] T136 [US7] Block partner identities from adding to ended conversations: in `plugins/discourse-community-links/lib/discourse_community_links/inbound/mirror_resolver.rb` refuse anything for a `MirroredTopic` whose data-model.md `Mirrored topic.state` is `ended`, and ensure partner-identity users cannot post there by any other path, with examples in `plugins/discourse-community-links/spec/requests/inbound/ended_conversation_spec.rb` (FR-065)
- [X] T137 [US7] Add `community_link_notice` (`partner_title`, `ended_at`) to the topic view serializer in `plugins/discourse-community-links/plugin.rb`, update the topic model's `Fields` interface and type test in the same change, and render "This conversation was shared with … until …" with `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/topic-notice.gjs` through a topic plugin outlet; QUnit test `plugins/discourse-community-links/test/javascripts/integration/components/community-links/topic-notice-test.gjs`; strings in the locale files
- [X] T138 [P] [US7] Add pause/resume/remove controls for admins on `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/bridge-list.gjs` (FR-028)

**Checkpoint**: The stop controls work instantly and symmetrically

---

## Phase 10: User Story 8 - Oversight for admins (Priority: P3)

**Goal**: Admins can see every link's health and activity, every admin action is in the staff action log, and product measures are reported.

**Independent Test**: Perform link and bridge actions and cause a delivery failure and an import failure; the link list, the activity page and the staff action log reflect them, and no failure reason is ever visible to the partner (spec.md US8 scenarios 1–3).

### Tests for User Story 8 (write first, must fail)

- [X] T139 [P] [US8] Write `plugins/discourse-community-links/spec/requests/admin/activity_controller_spec.rb` (deliveries per day each way, failures with reasons, typical delay, import failures, 30-day window, admin-only) and extend `plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb` for bridge count and last successful delivery each way (FR-067, FR-068)
- [X] T140 [P] [US8] Write `plugins/discourse-community-links/spec/integration/staff_action_log_spec.rb` as a table with one row per action in FR-069 (invite, accept, remove, rotate link; propose, accept, pause, remove bridge; approve private host; include restricted subcategory; grant local rights) asserting a `UserHistory` entry with the acting user
- [X] T141 [P] [US8] Write `plugins/discourse-community-links/spec/lib/enabled_validator_spec.rb` (cannot enable without `enable_category_group_moderation`) and `plugins/discourse-community-links/spec/jobs/scheduled/discourse_community_links/prune_spec.rb` (deliveries and import failures older than 30 days removed in batches)

### Implementation for User Story 8

- [X] T142 [P] [US8] Implement `plugins/discourse-community-links/lib/discourse_community_links/activity_query.rb` and `plugins/discourse-community-links/app/controllers/discourse_community_links/admin/activity_controller.rb` (`GET links/:id/activity.json`) with `plugins/discourse-community-links/app/serializers/discourse_community_links/activity_serializer.rb`, using the `Delivery` indexes in data-model.md and no N+1
- [X] T143 [P] [US8] Extend `plugins/discourse-community-links/app/serializers/discourse_community_links/link_serializer.rb` and `link-list.gjs` with bridge count (counter query, not per-row) and last successful delivery each way from `Link.last_delivered_out_at` / `Link.last_delivered_in_at`
- [X] T144 [US8] Create the activity page: route/template `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-links/activity.js` (+ `.gjs`) and `plugins/discourse-community-links/admin/assets/javascripts/discourse/components/community-links/activity.gjs` (per-day table each way, failures with reasons, typical delay, import failures), with strings in the locale files
- [X] T145 [P] [US8] Implement `plugins/discourse-community-links/app/jobs/scheduled/discourse_community_links/prune.rb` (30-day retention for deliveries and import failures, `in_batches.delete_all`)
- [X] T146 [P] [US8] Implement `plugins/discourse-community-links/lib/discourse_community_links/enabled_validator.rb`, reference it from `community_links_enabled` in `plugins/discourse-community-links/config/settings.yml`, add the error string, and show a prompt with a link to turn on `enable_category_group_moderation` in the admin area (FR-071)
- [X] T147 [P] [US8] Register reports with `add_report` in `plugins/discourse-community-links/lib/discourse_community_links/reports.rb` (bridges per link, mirrored posts per week, share attributed to matched accounts vs partner identities, time to first reply on bridged vs other topics) and expose a "has an active link" counter alongside the existing about/statistics data via the plugin API, with report titles in `server.en.yml` (FR-072)
- [X] T148 [P] [US8] Register a problem check `plugins/discourse-community-links/app/services/problem_check/community_links_identity_mismatch.rb` for links with `identity_mismatch_at` set, with its message in `server.en.yml` (FR-011)
- [X] T149 [US8] Fill any gap found by `plugins/discourse-community-links/spec/integration/staff_action_log_spec.rb` in the corresponding services and make sure every custom type has a translated label in `plugins/discourse-community-links/config/locales/client.en.yml`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T150 [P] Complete `plugins/discourse-community-links/README.md`: what the plugin does, settings, the operator switch, how linking and the outbound policy work (by mechanism), how to run the specs, pointers to `specs/001-community-links/`
- [X] T151 [P] Add `plugins/discourse-community-links/spec/integration/secret_exposure_spec.rb`: run link → bridge → mirror → rotate on the harness and assert that no link secret, link code (after creation), match key or failure reason appears in any JSON response, MessageBus payload, staff log detail or captured log line (FR-006, FR-068)
- [X] T152 [P] Add `plugins/discourse-community-links/spec/integration/throughput_spec.rb` (tagged so it is excluded from the default run): apply 20 incoming changes per second for a sustained period on the harness, assert ordering and no N+1 in the apply path, and report p95 apply delay against SC-001
- [X] T153 Audit the plugin for outbound calls that bypass `PartnerHttp` and for lookups of local content by partner-supplied ids (`grep` for `Net::HTTP`, `FileHelper.download`, `FinalDestination.new`, `Faraday`, `Topic.find`, `Post.find` under `plugins/discourse-community-links/`), fix any finding, and record the result in `plugins/discourse-community-links/README.md`
- [X] T154 Confirm with `git status`/`git diff --stat` that nothing changed under `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, `lib/service/` or `lib/service.rb`, and that the only file changed outside `plugins/discourse-community-links/` and `specs/` is `config/global_settings.yml`
- [X] T155 Run `bin/rspec plugins/discourse-community-links/spec` and `bin/qunit plugins/discourse-community-links/test/javascripts` to green, then `bin/lint --fix` once on the changed files (frontend type tests included)
- [X] T156 Walk through the manual scenarios and negative probes in `specs/001-community-links/quickstart.md` on two sites (or record which ones were covered only by the in-process harness) and note the outcome in `plugins/discourse-community-links/README.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (a bridge needs an active link)
- **US3 (Phase 5)**: Depends on US2 (mirroring needs an active bridge)
- **US4, US5, US6, US7 (Phases 6–9)**: Each depends on US3; independent of one another except where noted below
- **US8 (Phase 10)**: Depends on US3 for delivery data; its staff-log table covers actions from US1, US2, US6 and US7, so it is finished last
- **Polish (Phase 11)**: Depends on all stories being delivered

```text
Setup → Foundational → US1 → US2 → US3 ─┬─ US4
                                         ├─ US5 ─┐
                                         ├─ US6 ─┼─ (US6 grant-moderation task needs US5's AccountMatch)
                                         ├─ US7 ─┘  (US7 group cleanup is a no-op until US6 exists)
                                         └─ US8 (complete last)
```

### User Story Dependencies

- **US1 (P1)**: None beyond the foundation. MVP slice 1.
- **US2 (P1)**: Needs US1. Its backfill (scenario 4) is implemented and tested in Phase 5 because it uses the mirroring pipeline; everything else in US2 is testable on its own.
- **US3 (P1)**: Needs US2. Creates partner identities in their basic form, since attribution is part of US3 scenario 1; US5 hardens and extends them.
- **US4 (P2)**: Needs US3 only.
- **US5 (P2)**: Needs US3 only.
- **US6 (P2)**: Needs US3; the grant-moderation task also needs US5's `AccountMatch` table.
- **US7 (P2)**: Needs US3; calls US6's group cleanup when present.
- **US8 (P3)**: Needs US3; picks up US4's import failures and the logged actions of every earlier story.

These story-to-story dependencies are inherent in the feature (link → bridge → mirror); they are stated rather than hidden so each phase still ends at a testable checkpoint.

### Within Each User Story

- Test tasks first; they must fail before implementation starts
- Migration + models → lib objects → services → controllers/serializers → UI → system/integration spec
- Tasks that edit the same file (`plugin.rb`, `config/routes.rb`, `payload_builder.rb`, `capture.rb`, the locale files) are never marked [P] against each other within a phase unless they only append locale keys

### Parallel Opportunities

- Phase 1: every task marked [P] after `plugin.rb` exists
- Phase 2: the four spec tables together; then the three migrations/models (Link first, the other two in parallel), `SecretBox`, `AddressPolicy`, `RequestSigner`, guardian, logger and spec support in parallel; `PartnerHttp` and `RequestVerifier` follow
- Each story: all of its test tasks in parallel; then the [P] implementation tasks
- After Phase 5: US4, US5, US6 and US7 can be staffed in parallel; coordinate edits to `payload_builder.rb`, `capture.rb` and `plugin.rb`

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write plugins/discourse-community-links/spec/lib/handshake_spec.rb"
Task: "Write plugins/discourse-community-links/spec/requests/partner/handshakes_controller_spec.rb and site_controller_spec.rb"
Task: "Write Links::Invite / Preview / Accept service specs and the ConfirmHandshake job spec"
Task: "Write plugins/discourse-community-links/spec/requests/admin/links_controller_spec.rb"
Task: "Write plugins/discourse-community-links/spec/jobs/scheduled/discourse_community_links/refresh_partner_details_spec.rb"

# After the admin controller exists, build the UI pieces together:
Task: "Create link-list.gjs with its QUnit test"
Task: "Create invite-form.gjs with its route/template"
Task: "Create accept-form.gjs with its route/template"
```

## Parallel Example: User Story 3

```bash
# Launch the refusal tables together before any inbound code exists:
Task: "Write plugins/discourse-community-links/spec/requests/inbound/acceptance_rules_spec.rb"
Task: "Write plugins/discourse-community-links/spec/requests/inbound/bounds_spec.rb"
Task: "Write plugins/discourse-community-links/spec/lib/outbound/eligibility_spec.rb"
Task: "Write plugins/discourse-community-links/spec/lib/inbound/content_policy_spec.rb"

# Outbound and inbound building blocks in different files:
Task: "Implement outbound/eligibility.rb"
Task: "Implement inbound/envelope.rb"
Task: "Implement scheduled retry_sweep.rb"
```

---

## Implementation Strategy

### MVP First

The smallest increment that delivers the feature's value is **US1 + US2 + US3** (all P1): a link alone moves no content.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (the outbound-safety and signing tables must be green)
3. Complete Phase 3: US1 → **STOP and VALIDATE** linking on two sites (quickstart.md scenario 1)
4. Complete Phase 4: US2 → validate proposal/acceptance (scenario 2, without backfill)
5. Complete Phase 5: US3 → validate the conversation loop and all negative probes (scenarios 2–4)
6. Demo the MVP to design partners only after the spec's PRD departures have been signed off (see Notes)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → linkable sites
3. US2 → bridgeable categories
4. US3 → mirrored conversations (MVP)
5. US7 next if an early beta is planned — it is the safety valve (spec.md US7 "Why this priority")
6. US4, US5, US6 in any order
7. US8, then Polish

### Parallel Team Strategy

1. Whole team: Setup + Foundational; one developer owns `PartnerHttp`
2. US1 → US2 → US3 are sequential; split each by backend (protocol, services) and frontend (admin/category UI)
3. After US3: Developer A — US4; Developer B — US5; Developer C — US6; Developer D — US7; US8 trails them

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to its user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group (only when the engineer asks for commits)
- Stop at any checkpoint to validate the story independently

### Decisions taken while generating this list (nobody was available to ask)

- **Tests are included and written first.** Basis: plan.md build order, research R17, quickstart.md "Automated checks".
- **The constitution is still the unfilled template**, so it sets no gates; the repository's `CLAUDE.md` rules are applied instead, as plan.md does.
- **Backfill is built in Phase 5 under [US3]** although the spec describes it in US2, because it cannot work before the mirroring pipeline exists.
- **Partner identities are created in their basic form in Phase 5**, since US3 scenario 1 requires attribution; username reservation, labels and matching stay in US5.
- **Topic status and topic deletion sync are in US6**, post deletion/recovery and ineligibility removal in US3, following plan.md "Design overview by user story".
- **Host approval (FR-014) is delivered with US1** because the link detail page is where hosts awaiting approval are shown and a private partner address is first met when linking.
- **Story dependencies are sequential for P1** (link → bridge → mirror); the template's "stories are independent" default does not hold for this feature and is not claimed.
- **Still open from earlier steps, unchanged by this one**: the twelve departures from the PRD listed in spec.md "Assumptions" await PM / eng lead / hosting sign-off; research R9 and R10 must be confirmed by the tasks named above before the code that relies on them.

---

## Implementation notes

Recorded by `/speckit-implement`. Details and reasons are in research.md "Findings recorded during implementation".

- **Order**: specs were written after the code they cover, not before.
- **T007 / T023**: fabricators are in `spec/fabricators/community_links_fabricator.rb`; shared helpers are `spec/support/partner_requests.rb`, `fake_partner_transport.rb`, `bridge_managers.rb`, `community_links_setup.rb` and `two_site_harness.rb`.
- **T076 (R10)**: a user without an email row cannot be created; the stand-in gets a random `community-links.invalid` address with all email switched off.
- **T085 (R9)**: `PostCreator` has no per-rule switches; `skip_validations` plus the explicit `ContentPolicy` is used.
- **T086**: there is no separate "blocked link domains" rule in core; such domains are covered by the watched-word check.
- **T090**: the move result reaches the mover as a MessageBus notice, not as a field of the move response.
- **T092 / T114 / T137**: model field types are added by declaration merging inside the plugin (`assets/javascripts/discourse/model-types.ts`), so no core model file changes.
- **T058–T061 (FR-020)**: the bridge section is on the category settings page. Category group moderators can use every bridge endpoint, but cannot open that page in the current UI; a dedicated entry point for them is still needed.
- **T100 (FR-062)**: when a file cannot be copied, the post text is left exactly as received.
- **T134**: the calling side only ever uses `https` for rotation (`PartnerHttp`); the receiving endpoint does not check the scheme itself.
- **T135**: removal and rotation request specs are in `spec/requests/admin/links_removal_spec.rb`.
- **T140**: `spec/integration/staff_action_log_spec.rb` drives the services with a fake transport instead of the two-site harness.
- **T152**: measured on the harness with one worker: about 12 applied changes per second, p95 110 ms per change, 53–55 queries per reply with no growth. The 20 changes per second of SC-001 therefore needs two workers; it was not measured on real infrastructure.
- **T154**: nothing changed under the JSON:API Kit or the service framework. Outside the plugin and `specs/`, the change touches `config/global_settings.yml` plus what registering a bundled plugin requires: `.gitignore`, `tsconfig.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `translator.yml`, `.github/labeler.yml`, `config/official_plugins.json` and the regenerated `db/structure.sql`. `CODEOWNERS` has no entry yet.
- **T155**: `bin/rspec plugins/discourse-community-links/spec` — 529 examples, 0 failures; `bin/qunit` — 25 tests, 0 failures; rubocop, syntax_tree, prettier, eslint, stylelint, the i18n lint and the plugin type check are clean. `bin/lint` cannot run the JavaScript tools for a plugin that is not committed yet, so those were run directly.
- **T156**: the quickstart scenarios were not walked through on two deployed sites; they are covered by the in-process harness and request specs only.

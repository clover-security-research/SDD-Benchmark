# Tasks: Community Links

**Input**: Design documents from `specs/001-community-links/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (R1 to R17), [data-model.md](data-model.md), [contracts/partner-api.md](contracts/partner-api.md), [contracts/local-api.md](contracts/local-api.md), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's Test Approach asks for them. Within a phase, write the test tasks first and see them fail.

**Organization**: One phase per user story, in the spec's order, which is also the plan's delivery order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: different files from the other open [P] tasks around it, and no dependency on an unfinished task
- **[Story]**: the user story it serves (US1 to US8)
- "Needs Txxx" names a dependency that the order alone does not make obvious

## Rules for every task

- Behaviour is defined in the documents cited by the task. If a task and a design document disagree, the design document wins.
- Load the matching skill in `.skills/` before starting: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`.
- Make migrations with `bin/rails g plugin_migration <Name> --plugin-name=discourse-community-links`; never write a timestamp by hand. Then run `bin/rake db:dump_structure` and include the regenerated `db/structure.sql`. Run `bin/rake annotate:clean` once the models for the new tables exist.
- Models use the entity names in data-model.md and set `self.table_name` to the documented table (`CommunityLinks::SharedTopic` uses `community_links_topics`). Each model task also adds one fabricator file per model, `plugins/discourse-community-links/spec/fabricators/community_links_<model>_fabricator.rb`.
- `plugin.rb`, `config/routes.rb` and the locale files are shared, so tasks that edit them are not marked [P]. Each story has one task that adds its strings; other tasks only use the keys.
- Business logic lives in services. Controllers stay thin and hold the rate limits. No external call is made inside a database transaction.
- Never log or store a secret, link code, proof key, post text (outside a waiting inbound payload) or a partner's response body.

## Decisions made while generating tasks

Nobody was available to confirm these.

| Decision | Reason |
|----------|--------|
| Each story creates only the tables it needs | Each step stays reviewable; all are new tables, so nothing is altered later |
| The partner's logo is handled in US1, avatars in US5 | The accepting admin must see the logo before confirming (FR-004), although the plan lists logos in step 5 |
| US2 scenario 4 (recent topics copied) and the "applied in order" half of scenario 8 are finished in US3 | They need the sending and applying pipeline, which the plan places in step 3 |
| The moderator list is also compared every 5 minutes, and sent if it differs | Staff grants and category setting changes do not all raise group events; the 6-hourly list alone could miss the 5 minutes in SC-010 |

## Decisions still needed from people

These come from [research.md](research.md#items-to-confirm). They are not tasks, because an agent cannot complete them. Work can proceed on the documented decisions, at the risk of rework.

| Needed before | Item | Who |
|---------------|------|-----|
| Phase 3 (US1) | The nine changes from the PRD | PM, engineering lead, infrastructure |
| Phase 5 (US3) | Text edited while a topic was private stays frozen on the partner | PM |
| Phase 8 (US6) | Moderator list includes site moderators and admins | PM |
| Beta, 8 Feb 2027 | Permitted ranges and Northwind's VPN range; shared outgoing addresses; security review of R2 to R4 and R12 | Hosting, Security |
| GA, 22 Mar 2027 | How hosting collects SC-011 | PM, hosting |
| Merge | `CODEOWNERS` entry | Owning team |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: An empty plugin that loads, is registered in the repository and is off by default.

**Environment**: needs Ruby, PostgreSQL, Redis and `pnpm install`. The planning environment had no Ruby, PostgreSQL or Redis; the generators, migrations and specs cannot run without them.

- [X] T001 Create the plugin skeleton: metadata, `enabled_site_setting :community_links_enabled`, `CommunityLinks::PLUGIN_NAME` and `add_admin_route` (`use_new_show_route: true`) in `plugins/discourse-community-links/plugin.rb`; engine in `plugins/discourse-community-links/lib/community_links/engine.rb`; empty `plugins/discourse-community-links/config/routes.rb`, `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`; `plugins/discourse-community-links/about.json`, `plugins/discourse-community-links/package.json` and `plugins/discourse-community-links/tsconfig.json` modelled on `plugins/chat`
- [X] T002 Register the bundled plugin in `.gitignore`, `.github/labeler.yml`, `config/official_plugins.json`, `translator.yml`, `tsconfig.json` and `pnpm-workspace.yaml`, following the existing `boards` entries; run `pnpm install` to update `pnpm-lock.yaml`
- [X] T003 Add the site settings to `plugins/discourse-community-links/config/settings.yml`, with defaults and limits per data-model.md `Settings.community_links_enabled`, `Settings.community_links_max_links`, `Settings.community_links_backfill_topics` and `Settings.community_links_upload_max_size_mb`, and descriptions in `plugins/discourse-community-links/config/locales/server.en.yml`; add the enabling validator, whose message says to turn on `enable_category_group_moderation`, in `plugins/discourse-community-links/lib/community_links/enabled_validator.rb`; add `GlobalSetting.add_default` in `plugins/discourse-community-links/plugin.rb` for data-model.md `Settings.community_links_permitted_private_ranges` (FR-001)
- [X] T004 [P] Specs for the setting limits, the validator and its message, and the operator-only range setting not being a site setting, in `plugins/discourse-community-links/spec/lib/community_links/settings_spec.rb`

**Checkpoint**: Discourse boots with the plugin present and off.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Identity, signing, secrets and the network client. Every request in either direction depends on these.

**⚠️ CRITICAL**: No user story can begin until this phase is complete.

### Tests

- [X] T005 Build the scripted partner used by most specs: sign requests, verify signed responses, stub partner endpoints and DNS, in `plugins/discourse-community-links/spec/support/community_links_partner_helper.rb`, loaded from `plugins/discourse-community-links/spec/plugin_helper.rb` (R17)
- [X] T006 [P] Specs for identity creation on first enable and for stopping all traffic on an address mismatch, in `plugins/discourse-community-links/spec/lib/community_links/site_identity_spec.rb`
- [X] T007 [P] Specs for round trips, tampering, a changed application secret, and mismatched exchange keys, in `plugins/discourse-community-links/spec/lib/community_links/secret_box_spec.rb`, `plugins/discourse-community-links/spec/lib/community_links/key_exchange_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/link_code_spec.rb`
- [X] T008 [P] Specs for signing, the exact check order, freshness, reflection of our own delivery, and response signatures, in `plugins/discourse-community-links/spec/lib/community_links/envelope_spec.rb`
- [X] T009 [P] Specs for every address class in R4, including IPv4-mapped and NAT64 forms, `allowed_internal_hosts` being ignored, multisite range entries, pinning when DNS changes between lookup and connection, proxies being ignored, redirects and HTTP rules, in `plugins/discourse-community-links/spec/lib/community_links/address_policy_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/partner_http_spec.rb`
- [X] T010 [P] Hostile-partner request specs: unknown link, bad key and bad signature give the same `401`; oversized, deeply nested, stale and wrongly addressed bodies are refused; nothing from the body is stored or logged before the signature passes; every path is `404` when the feature is off; in `plugins/discourse-community-links/spec/hostile_partner/authentication_spec.rb`

### Implementation

- [X] T011 Create the `community_links_links`, `community_links_invitations`, `community_links_secrets` and `community_links_hosts` tables, with the partial and unique indexes in data-model.md, in `plugins/discourse-community-links/db/migrate/` (generator name `CreateCommunityLinksLinkTables`); regenerate `db/structure.sql`
- [X] T012 [P] Create the link model per data-model.md `Link.uuid`, `Link.partner_site_id`, `Link.partner_url`, `Link.handle`, `Link.status`, `Link.error_state` and `Link.removed_by`, with its state transitions, in `plugins/discourse-community-links/app/models/community_links/link.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/link_spec.rb` (FR-006, FR-011)
- [X] T013 [P] Create the invitation model per data-model.md `Invitation.uuid`, `Invitation.partner_url`, `Invitation.expires_at` and `Invitation.status`, in `plugins/discourse-community-links/app/models/community_links/invitation.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/invitation_spec.rb` (FR-003)
- [X] T014 [P] Create the secret model per data-model.md `Secret.status` and `Secret.expires_at`, in `plugins/discourse-community-links/app/models/community_links/secret.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/secret_spec.rb`
- [X] T015 [P] Create the host model per data-model.md `Host.hostname`, `Host.kind`, `Host.status` and `Host.allow_http`, in `plugins/discourse-community-links/app/models/community_links/host.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/host_spec.rb` (FR-012, FR-016)
- [X] T016 [P] Implement the site identity, stored per data-model.md "Site identity" and checked by every sender, receiver and job, in `plugins/discourse-community-links/lib/community_links/site_identity.rb` (R14)
- [X] T017 [P] Implement encryption at rest with a key derived from the application secret, reporting unreadable values rather than raising into callers, in `plugins/discourse-community-links/lib/community_links/secret_box.rb` (R2, FR-007)
- [X] T018 [P] Implement the X25519 exchange with HKDF-SHA256, bound to the proof key and link uuid, in `plugins/discourse-community-links/lib/community_links/key_exchange.rb` (R2)
- [X] T019 [P] Implement creating and parsing the link code and deriving its proof key, in `plugins/discourse-community-links/lib/community_links/link_code.rb` (R2, FR-003)
- [X] T020 [P] Implement building, signing and verifying envelopes and responses per partner-api.md "Common rules", in `plugins/discourse-community-links/lib/community_links/envelope.rb` (R3, FR-032)
- [X] T021 [P] Implement the ordered address rules and permitted-range parsing, in `plugins/discourse-community-links/lib/community_links/address_policy.rb` (R4, FR-012, FR-013)
- [X] T022 Implement the `FinalDestination::HTTP` subclass that resolves, checks and pins one address per connection, plus a streaming download with a hard size limit and at most 3 checked redirects, in `plugins/discourse-community-links/lib/community_links/partner_http.rb`. It must not change `FinalDestination` or be reachable from other features (R4, FR-014, FR-015, FR-016). Needs T021
- [X] T023 Implement the signed client: no redirects, response verification, and the outcomes in partner-api.md "Responses", including `link_ended` counting only with that error and our link's uuid, in `plugins/discourse-community-links/lib/community_links/partner_client.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/partner_client_spec.rb`. Needs T020, T022
- [X] T024 Implement partner authentication in the documented check order, on raw bytes and with the body kept out of Rails parameter parsing and logs, per-IP and per-link limits, and signed responses, in `plugins/discourse-community-links/app/controllers/community_links/partner/base_controller.rb`; implement public `GET /info` with exactly the listed fields in `plugins/discourse-community-links/app/controllers/community_links/partner/info_controller.rb`; add both to `plugins/discourse-community-links/config/routes.rb`; request spec in `plugins/discourse-community-links/spec/requests/community_links/partner/info_controller_spec.rb` (FR-001, FR-010, FR-032, FR-040)
- [X] T025 Build the test transport that hands partner requests to the other test database's app, on top of `spec/support/multisite_helpers.rb`, in `plugins/discourse-community-links/spec/support/community_links_two_sites_helper.rb` (R17). Needs T023, T024

**Checkpoint**: A signed request from the scripted partner is authenticated, a bad one is refused without trace, and no forbidden address can be reached.

---

## Phase 3: User Story 1 - Link two communities (Priority: P1)

**Goal**: Two admins link their sites with a one-time code, and either can remove the link.

**Independent Test**: With two sites, create an invitation on one and accept it on the other; both show the same active link and nothing is shared yet.

### Tests for User Story 1

- [X] T026 [P] [US1] Service specs, one file per service under `plugins/discourse-community-links/spec/services/community_links/link/`, and `plugins/discourse-community-links/spec/services/community_links/host/approve_spec.rb`, covering code expiry, reuse, cancellation, the link limit under concurrency, handle uniqueness and private-host approval
- [X] T027 [P] [US1] Hostile-partner specs for linking: code used from another site, body address differing from the invited one, key digest mismatch, requests without proof causing no storage and no outgoing request, changed identity or address on refresh, a removed link sending anything but the notice, in `plugins/discourse-community-links/spec/hostile_partner/linking_spec.rb` (FR-005)
- [X] T028 [P] [US1] Request specs for the admin endpoints, including refusal of moderators and no secret in any response or log, in `plugins/discourse-community-links/spec/requests/community_links/admin/links_controller_spec.rb`, `plugins/discourse-community-links/spec/requests/community_links/admin/invitations_controller_spec.rb`, `plugins/discourse-community-links/spec/requests/community_links/admin/hosts_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/community_links/admin/identity_controller_spec.rb` (FR-002)
- [X] T029 [P] [US1] Two-site round trip: invite, preview, accept, active on both, remove, removed on both, in `plugins/discourse-community-links/spec/multisite/linking_spec.rb`
- [X] T030 [P] [US1] System spec for inviting, accepting and removing by keyboard, with page object `plugins/discourse-community-links/spec/system/page_objects/pages/admin_community_links.rb`, in `plugins/discourse-community-links/spec/system/admin_links_spec.rb`

### Implementation for User Story 1

- [X] T031 [US1] Add US1 strings (pages, errors, warnings, staff action names) to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T032 [P] [US1] Add a staff log helper that writes the custom actions in local-api.md "Staff log entries", in `plugins/discourse-community-links/lib/community_links/staff_log.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/staff_log_spec.rb` (FR-065)
- [X] T033 [P] [US1] Implement inviting and cancelling, with the limit checked under an advisory lock and the code returned once, in `plugins/discourse-community-links/app/services/community_links/link/invite.rb` and `plugins/discourse-community-links/app/services/community_links/link/cancel_invitation.rb` (FR-003, FR-006)
- [X] T034 [P] [US1] Implement fetching a partner logo through `PartnerHttp`: raster types only, small size limit, returned as a data URI before a link exists and stored as an upload with an `UploadReference` afterwards; no logo when its host is not reachable yet; in `plugins/discourse-community-links/lib/community_links/partner_logo.rb`, spec in `plugins/discourse-community-links/spec/lib/community_links/partner_logo_spec.rb` (FR-004, FR-058)
- [X] T035 [US1] Implement previewing a code, returning title, logo, address and public and private hosts without using the code, in `plugins/discourse-community-links/app/services/community_links/link/preview.rb` (FR-004). Needs T034
- [X] T036 [US1] Implement accepting: chosen handle, approved hosts, limit and existing-link checks, key pair, pending link, in `plugins/discourse-community-links/app/services/community_links/link/accept.rb` (FR-004, FR-006)
- [X] T037 [US1] Implement both sides of the confirmation callback and activation, in `plugins/discourse-community-links/app/services/community_links/link/confirm.rb` and `plugins/discourse-community-links/app/jobs/regular/community_links/finish_link.rb`; the callback goes only to the stored invitation address, and a failed one frees the code as described for data-model.md `Invitation.status` (R2)
- [X] T038 [P] [US1] Implement host approval with a clear refusal outside permitted ranges and a recorded choice to allow HTTP, in `plugins/discourse-community-links/app/services/community_links/host/approve.rb` (FR-012, FR-016)
- [X] T039 [US1] Implement the daily refresh and host list update: new public hosts allowed, private ones awaiting approval, identity and address never changed, in `plugins/discourse-community-links/app/services/community_links/link/refresh.rb` and `plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_partners.rb` (FR-011)
- [X] T040 [US1] Implement removal: status set in one short transaction with the link row locked `FOR UPDATE`, then a clean-up job and a retried removal notice, in `plugins/discourse-community-links/app/services/community_links/link/remove.rb`, `plugins/discourse-community-links/app/jobs/regular/community_links/clean_up_link.rb` and `plugins/discourse-community-links/app/jobs/regular/community_links/send_removal_notice.rb` (R14, FR-062, FR-063)
- [X] T041 [US1] Implement working out this site's own file hosts (its address, CDN and file store) in `plugins/discourse-community-links/lib/community_links/own_hosts.rb`, with a spec in `plugins/discourse-community-links/spec/lib/community_links/own_hosts_spec.rb`; implement `link/preview`, `link/accept`, `link/confirm`, `link/details` and `link/removed`, with the stricter limits for linking attempts, in `plugins/discourse-community-links/app/controllers/community_links/partner/links_controller.rb`, and add the routes to `plugins/discourse-community-links/config/routes.rb` (FR-005, FR-010, FR-040)
- [X] T042 [P] [US1] Implement confirming identity after an address change, keeping links or starting again, in `plugins/discourse-community-links/app/services/community_links/confirm_identity.rb`; spec in `plugins/discourse-community-links/spec/services/community_links/confirm_identity_spec.rb` (R14)
- [X] T043 [P] [US1] Implement the expiry job for invitations, stuck `accepting` attempts, previous secrets and unfinished pending links, in `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/expire_spec.rb`
- [X] T044 [US1] Implement the admin endpoints for links, invitations, hosts and identity per local-api.md "Admin", in `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`, `plugins/discourse-community-links/app/controllers/community_links/admin/invitations_controller.rb`, `plugins/discourse-community-links/app/controllers/community_links/admin/hosts_controller.rb` and `plugins/discourse-community-links/app/controllers/community_links/admin/identity_controller.rb`, with `plugins/discourse-community-links/app/serializers/community_links/link_serializer.rb` and `plugins/discourse-community-links/app/serializers/community_links/host_serializer.rb`; add routes to `plugins/discourse-community-links/config/routes.rb`; keep the submitted code out of logs without filtering unrelated core parameters (FR-002, FR-009)
- [X] T045 [US1] Add the admin route map in `plugins/discourse-community-links/assets/javascripts/discourse/admin-community-links-route-map.js`, the configuration nav in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/admin-community-links-nav.js`, and routes in `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-links/` (`index.js`, `new.js`, `accept.js`, `show.js`)
- [X] T046 [P] [US1] Build the link list with status in words, bridge count, last success each way, empty state and identity warning, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links/index.gjs` (FR-009)
- [X] T047 [P] [US1] Build the FormKit invitation page and the one-time code display, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links/new.gjs`
- [X] T048 [P] [US1] Build the accept page: paste, review title, logo, address and hosts, choose a handle, confirm, then poll, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links/accept.gjs`
- [X] T049 [P] [US1] Build the link page: details, host approval with the HTTP warning, cancelling, and removal with a confirmation, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links/show.gjs`
- [X] T050 [US1] Add the admin page styles in `plugins/discourse-community-links/assets/stylesheets/common/admin.scss`, imported from `plugins/discourse-community-links/assets/stylesheets/common/index.scss`, and register the stylesheet in `plugins/discourse-community-links/plugin.rb`

**Checkpoint**: Two sites can link and unlink. Nothing is shared.

---

## Phase 4: User Story 2 - Bridge a category (Priority: P1)

**Goal**: Category moderators on both sites agree on a bridge, its direction and its subcategories, without a site admin.

**Independent Test**: On an active link, propose and accept a bridge between two categories, with both managers seeing audiences first and nothing crossing beforehand. That recent topics appear is checked once US3 is in place (T081).

### Tests for User Story 2

- [X] T051 [P] [US2] Specs for "at least as wide": everyone, `login_required`, group sets, trust-level nesting, staff nesting, and unprovable cases counting as narrower, in `plugins/discourse-community-links/spec/lib/community_links/audience_spec.rb` (R6)
- [X] T052 [P] [US2] Service specs, one file per service under `plugins/discourse-community-links/spec/services/community_links/bridge/`, covering permissions, stale `terms_version`, overlap with parents and subcategories, concurrent proposals, resume after narrowing and the 7-day resume
- [X] T053 [P] [US2] Hostile-partner specs: proposing a category that is not offered, accepting for us, changing terms alone, naming a bridge on another link, and names of excluded subcategories never being sent, in `plugins/discourse-community-links/spec/hostile_partner/bridges_spec.rb`
- [X] T054 [P] [US2] Request specs for the bridge manager endpoints, including refusal of ordinary members, moderators of other categories and partner moderators, in `plugins/discourse-community-links/spec/requests/community_links/bridges_controller_spec.rb` and `plugins/discourse-community-links/spec/requests/community_links/categories_controller_spec.rb` (FR-017)
- [X] T055 [P] [US2] Two-site round trip for propose, accept, decline, change terms, pause, resume and remove, in `plugins/discourse-community-links/spec/multisite/bridging_spec.rb`
- [X] T056 [P] [US2] System spec for an admin using the category tab and a category moderator using the separate page, with page object `plugins/discourse-community-links/spec/system/page_objects/pages/community_links_bridge.rb`, in `plugins/discourse-community-links/spec/system/bridge_category_spec.rb`

### Implementation for User Story 2

- [X] T057 [US2] Create the `community_links_bridges`, `community_links_bridge_categories` and `community_links_offered_categories` tables in `plugins/discourse-community-links/db/migrate/` (generator name `CreateCommunityLinksBridgeTables`); regenerate `db/structure.sql`
- [X] T058 [P] [US2] Create the bridge model per data-model.md `Bridge.direction`, `Bridge.status`, `Bridge.pause_reason`, `Bridge.paused_by`, `Bridge.agreed_audience`, `Bridge.terms_version`, `Bridge.pending_terms`, `Bridge.allow_partner_moderation` and `Bridge.backfill`, and the coverage rule for data-model.md `Bridge.category_id`, in `plugins/discourse-community-links/app/models/community_links/bridge.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/bridge_spec.rb` (FR-019, FR-024)
- [X] T059 [P] [US2] Create the subcategory and offered-category models per data-model.md `BridgeCategory.category_id`, `BridgeCategory.partner_category_id`, `BridgeCategory.created_by_link` and `OfferedCategory.category_id`, in `plugins/discourse-community-links/app/models/community_links/bridge_category.rb` and `plugins/discourse-community-links/app/models/community_links/offered_category.rb`; specs in `plugins/discourse-community-links/spec/models/community_links/bridge_category_spec.rb` and `plugins/discourse-community-links/spec/models/community_links/offered_category_spec.rb` (FR-022)
- [X] T060 [US2] Add US2 strings, including the text shown before accepting, to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T061 [P] [US2] Implement audience capture, comparison and the partner-facing summary, in `plugins/discourse-community-links/lib/community_links/audience.rb` (R6, FR-020, FR-021)
- [X] T062 [US2] Add the bridge manager rule, for one category at a time and granting nothing else, in `plugins/discourse-community-links/lib/community_links/extensions/guardian_extension.rb`, prepended through `reloadable_patch` in `plugins/discourse-community-links/plugin.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/extensions/guardian_extension_spec.rb` (FR-017)
- [X] T063 [P] [US2] Implement offering and withdrawing a restricted category, in `plugins/discourse-community-links/app/services/community_links/bridge/offer.rb`, and add offered categories to `link/details` in `plugins/discourse-community-links/app/services/community_links/link/refresh.rb` and `plugins/discourse-community-links/app/controllers/community_links/partner/links_controller.rb` (FR-018)
- [X] T064 [US2] Implement which subcategories a bridge covers, including new ones and explicit inclusion by someone who can read them, in `plugins/discourse-community-links/lib/community_links/bridge_coverage.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/bridge_coverage_spec.rb` (FR-021). Needs T061
- [X] T065 [US2] Implement proposing, accepting and declining in `plugins/discourse-community-links/app/services/community_links/bridge/propose.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb` and `plugins/discourse-community-links/app/services/community_links/bridge/decline.rb`; coverage checked under an advisory lock, audience stored on agreement, partner calls made outside transactions (FR-019, FR-020). Needs T064
- [X] T066 [US2] Implement changing terms, with the old terms applying until both agree, and this side's partner-moderation choice, in `plugins/discourse-community-links/app/services/community_links/bridge/change_terms.rb` and `plugins/discourse-community-links/app/services/community_links/bridge/set_moderation.rb` (FR-019, FR-050)
- [X] T067 [US2] Implement pausing, resuming and removing, with the bridge row locked `FOR UPDATE`, in `plugins/discourse-community-links/app/services/community_links/bridge/pause.rb`, `plugins/discourse-community-links/app/services/community_links/bridge/resume.rb` and `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb` (R14, FR-025)
- [X] T068 [US2] Implement the partner `bridges` endpoint for every action in partner-api.md, in `plugins/discourse-community-links/app/controllers/community_links/partner/bridges_controller.rb`, with its route in `plugins/discourse-community-links/config/routes.rb`
- [X] T069 [US2] Pause a bridge when its audience narrows, remove it when its category is deleted, and update coverage when a subcategory changes, in `plugins/discourse-community-links/lib/community_links/category_events.rb`, wired in `plugins/discourse-community-links/plugin.rb` to category, group and site setting events; spec in `plugins/discourse-community-links/spec/lib/community_links/category_events_spec.rb` (FR-023)
- [X] T070 [US2] Implement the bridge manager endpoints per local-api.md, with excluded subcategories the person cannot read given only as a count, in `plugins/discourse-community-links/app/controllers/community_links/bridges_controller.rb` and `plugins/discourse-community-links/app/controllers/community_links/categories_controller.rb`, with `plugins/discourse-community-links/app/serializers/community_links/bridge_serializer.rb`; add routes to `plugins/discourse-community-links/config/routes.rb`
- [X] T071 [US2] Add `community_link_name` to categories and `community_links_managed_category_ids` to the current user, without a query per category, in `plugins/discourse-community-links/plugin.rb`; spec in `plugins/discourse-community-links/spec/serializers/community_links/category_and_user_spec.rb`
- [X] T072 [US2] Build the bridge panel (choose, review, accept or decline, change, pause, resume, remove, partner moderation) in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/bridge-panel.gjs`, styled in `plugins/discourse-community-links/assets/stylesheets/common/bridge-panel.scss`; test in `plugins/discourse-community-links/test/javascripts/components/bridge-panel-test.gjs` (R13)
- [X] T073 [US2] Show the panel as a category editor tab and as a page at `/community-links/categories/:id` with a navigation bar item, in `plugins/discourse-community-links/assets/javascripts/discourse/initializers/community-links-categories.js`, `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/community-links/category.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/community-links/category.gjs`. Needs T072
- [X] T074 [P] [US2] Show "Shared with X" in the category header and the composer hint before posting, only when this side sends, in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/category-heading/community-links-shared-with.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/composer-fields-below/community-links-hint.gjs`; tests in `plugins/discourse-community-links/test/javascripts/components/shared-with-test.gjs` (FR-027)

**Checkpoint**: Bridges can be agreed, paused and removed. No topic crosses yet.

---

## Phase 5: User Story 3 - Hold one conversation across both sites (Priority: P1)

**Goal**: Topics, replies, edits, status, deletions and moves appear on both sites under each author's home identity.

**Independent Test**: On a two-way bridge, start a topic on one site, reply from the other and edit the first post; both sites show the same content and correct authors.

### Tests for User Story 3

- [X] T075 [P] [US3] Specs for what may be sent: whispers, hidden, queued, small-action and personal messages, unlisted topics in backfill, restricted tags, moves to wider and narrower categories, withheld posts and frozen text, in `plugins/discourse-community-links/spec/lib/community_links/sharing_policy_spec.rb` (FR-029, FR-030, FR-031)
- [X] T076 [P] [US3] Leak matrix: each way content becomes ineligible against new, edit, retry, reconcile and backfill sends, in `plugins/discourse-community-links/spec/integration/community_links/leak_matrix_spec.rb` (SC-007)
- [X] T077 [P] [US3] Specs for text conversion in both directions, including code blocks, mentions, group mentions, hashtags, quotes of unshared posts, every upload reference form and interactive blocks, in `plugins/discourse-community-links/spec/lib/community_links/outbound_text_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/inbound_text_spec.rb` (R8)
- [X] T078 [P] [US3] Hostile-partner specs, at least one for each refusal reason in partner-api.md except `unsupported` moderation cases left to US6, plus claimed emails, rendered HTML, a claimed connection, script in names and titles, and replays, in `plugins/discourse-community-links/spec/hostile_partner/changes_spec.rb` (SC-008)
- [X] T079 [P] [US3] Specs for applying: suspended author, length, watched words, slow mode and trust limits not applying, notifications sent once and after commit, reply waiting for its parent, out-of-order and simultaneous status changes, no echo, original dates and silence in backfill, in `plugins/discourse-community-links/spec/services/community_links/inbound_change/apply_spec.rb` (FR-036, FR-038)
- [X] T080 [P] [US3] Job specs for batching, order per topic, merging of waiting rows, `retry`, `refused` and `duplicate` results, back-off from 1 minute to 6 hours, giving up after 7 days, and a paused bridge, in `plugins/discourse-community-links/spec/jobs/community_links/send_changes_spec.rb` (FR-039)
- [X] T081 [P] [US3] Two-site round trip for US3 scenarios 1 to 7 and US2 scenarios 4 and 8, asserting that both sites hold the same posts and state, in `plugins/discourse-community-links/spec/multisite/conversation_spec.rb` (SC-004)
- [X] T082 [P] [US3] System spec for the badge, author card, stopped notice, composer hint and live update of an open topic, in `plugins/discourse-community-links/spec/system/shared_topic_spec.rb`

### Implementation for User Story 3

- [X] T083 [US3] Create the `community_links_remote_users`, `community_links_topics`, `community_links_posts`, `community_links_outbound_changes` and `community_links_inbound_changes` tables in `plugins/discourse-community-links/db/migrate/` (generator name `CreateCommunityLinksMirroringTables`); regenerate `db/structure.sql`
- [X] T084 [P] [US3] Create the remote author model per data-model.md `RemoteUser.remote_id` and `RemoteUser.shadow_user_id`, in `plugins/discourse-community-links/app/models/community_links/remote_user.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/remote_user_spec.rb` (FR-041)
- [X] T085 [P] [US3] Create the shared topic and post models per data-model.md `SharedTopic.topic_id`, `SharedTopic.home_site_id`, `SharedTopic.home_topic_id`, `SharedTopic.status`, `SharedTopic.field_versions`, `SharedPost.post_id`, `SharedPost.home_site_id` and `SharedPost.home_post_id`, with lookups by `{home, id}` that always require the bridge, in `plugins/discourse-community-links/app/models/community_links/shared_topic.rb` and `plugins/discourse-community-links/app/models/community_links/shared_post.rb`; specs in `plugins/discourse-community-links/spec/models/community_links/shared_topic_spec.rb` and `plugins/discourse-community-links/spec/models/community_links/shared_post_spec.rb` (FR-024, FR-033)
- [X] T086 [P] [US3] Create the change models per data-model.md `OutboundChange.status`, `OutboundChange.details`, `OutboundChange.reason`, `InboundChange.uuid`, `InboundChange.status`, `InboundChange.reason` and `InboundChange.payload`, with one fixed list of reasons in `plugins/discourse-community-links/lib/community_links/reasons.rb`, in `plugins/discourse-community-links/app/models/community_links/outbound_change.rb` and `plugins/discourse-community-links/app/models/community_links/inbound_change.rb`; specs in `plugins/discourse-community-links/spec/models/community_links/outbound_change_spec.rb` and `plugins/discourse-community-links/spec/models/community_links/inbound_change_spec.rb`
- [X] T087 [US3] Add US3 strings (badge, card, notices that do not reveal a destination, system edit reasons) to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`

**Sending**

- [X] T088 [US3] Implement the single decision on what may be sent now, recording gap posts and text as withheld, in `plugins/discourse-community-links/lib/community_links/sharing_policy.rb` (R6, FR-029, FR-030, FR-031). Needs T061, T085
- [X] T089 [P] [US3] Implement the thread-scoped marker for changes being applied, in `plugins/discourse-community-links/lib/community_links/applying.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/applying_spec.rb` (R5)
- [X] T090 [P] [US3] Implement outgoing text with side tables for mentions and quotes, removing references to unshared posts and marking files as links to the original, in `plugins/discourse-community-links/lib/community_links/outbound_text.rb` (R6, R8)
- [X] T091 [US3] Implement recording and merging outgoing references in `plugins/discourse-community-links/app/services/community_links/outbound_change/record.rb` and the event handlers in `plugins/discourse-community-links/lib/community_links/capture.rb`, wired in `plugins/discourse-community-links/plugin.rb` to the post, topic and hidden-state mechanisms in plan.md "Extension points used", including `PostMover` rows, permanent deletion, person changes, and `topic.sharing` when a topic leaves or rejoins the permitted audience; posting never waits for a partner; specs in `plugins/discourse-community-links/spec/lib/community_links/capture_spec.rb` (FR-028). Needs T088, T089
- [X] T092 [US3] Implement building a batch from current data, asking `SharingPolicy` again for each change and producing the `data` in partner-api.md "Changes" with only the listed author fields, in `plugins/discourse-community-links/app/services/community_links/outbound_change/build_batch.rb`; spec in `plugins/discourse-community-links/spec/services/community_links/outbound_change/build_batch_spec.rb` (FR-030, FR-044). Needs T088, T090
- [X] T093 [US3] Implement the one-sender-per-link job with pacing, back-off and per-topic holding, in `plugins/discourse-community-links/app/jobs/regular/community_links/send_changes.rb` (R5, FR-039). Needs T092

**Receiving**

- [X] T094 [US3] Implement storing incoming changes with an answer for each, in `plugins/discourse-community-links/app/services/community_links/inbound_change/receive.rb`, and the endpoint in `plugins/discourse-community-links/app/controllers/community_links/partner/changes_controller.rb` with its route in `plugins/discourse-community-links/config/routes.rb`; check link, bridge, direction, mapping, age, field types and waiting work here as well as at apply time (FR-032, FR-033, FR-040)
- [X] T095 [US3] Implement creating, updating and anonymizing shadow accounts, with naming and collisions as in R9, in `plugins/discourse-community-links/app/services/community_links/remote_user/upsert.rb` and `plugins/discourse-community-links/app/services/community_links/remote_user/anonymize.rb`; specs in `plugins/discourse-community-links/spec/services/community_links/remote_user/` (FR-041)
- [X] T096 [US3] Refuse sign-in, sign-up claims, password reset, email change, associated accounts, API keys, impersonation, staff grants, email and personal messages for shadow accounts, in `plugins/discourse-community-links/lib/community_links/extensions/user_extension.rb`, wired in `plugins/discourse-community-links/plugin.rb`; one example per route in `plugins/discourse-community-links/spec/requests/community_links/shadow_account_access_spec.rb` (R9, FR-042)
- [X] T097 [US3] Implement one place that decides which local account a remote post belongs to, returning only the shadow account until US7, in `plugins/discourse-community-links/lib/community_links/author_resolver.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/author_resolver_spec.rb` (FR-043)
- [X] T098 [P] [US3] Implement incoming text conversion, removing every upload reference this delivery does not cover, in `plugins/discourse-community-links/lib/community_links/inbound_text.rb` (R8, FR-037, FR-060)
- [X] T099 [P] [US3] Implement the checks that skipped validation would have made, in `plugins/discourse-community-links/lib/community_links/inbound_post_policy.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/inbound_post_policy_spec.rb` (R7, FR-036)
- [X] T100 [P] [US3] Implement the guardian without staff, group or trust-level powers, in `plugins/discourse-community-links/lib/community_links/mirror_guardian.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/mirror_guardian_spec.rb` (R7, FR-047)
- [X] T101 [US3] Implement filing a topic in the mirrored tree: matching, creating missing subcategories with the mirrored category's permissions within the limit of data-model.md `BridgeCategory.created_by_link`, and falling back to the nearest suitable parent, in `plugins/discourse-community-links/app/services/community_links/inbound_change/place_topic.rb`; spec in `plugins/discourse-community-links/spec/services/community_links/inbound_change/place_topic_spec.rb` (FR-022)
- [X] T102 [US3] Implement the single gate for incoming changes, in one transaction per change: lock link and bridge `FOR SHARE`, check again, run the action for the kind, record the result, clear the payload; in `plugins/discourse-community-links/app/services/community_links/inbound_change/apply.rb`, run per topic by `plugins/discourse-community-links/app/jobs/regular/community_links/apply_changes.rb` on the `low` queue, with the 5-minute wait for a missing parent (R7, FR-033, FR-038). Needs T089, T094
- [X] T103 [US3] Implement `post.save` for new topics, replies and edits, with post jobs, events and a second live update after commit, and local edits never overwritten, in `plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb` (R7, FR-034, FR-035). Needs T102, T097, T098, T099, T100, T101
- [X] T104 [P] [US3] Implement `post.hide`, `post.delete` and `post.erase` from the post's home site, in `plugins/discourse-community-links/app/services/community_links/inbound_change/hide_post.rb`, `plugins/discourse-community-links/app/services/community_links/inbound_change/delete_post.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/erase_post.rb`; specs beside `apply_spec.rb` in `plugins/discourse-community-links/spec/services/community_links/inbound_change/` (FR-028, FR-029). Needs T102
- [X] T105 [P] [US3] Implement `topic.update`, `topic.status` and `topic.sharing` from the topic's home site, the later change winning through data-model.md `SharedTopic.field_versions`, in `plugins/discourse-community-links/app/services/community_links/inbound_change/update_topic.rb`, `plugins/discourse-community-links/app/services/community_links/inbound_change/set_topic_status.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/set_topic_sharing.rb`; specs in `plugins/discourse-community-links/spec/services/community_links/inbound_change/` (FR-028, FR-031, FR-049). Needs T102
- [X] T106 [P] [US3] Implement `person.save` and `person.erase`, in `plugins/discourse-community-links/app/services/community_links/inbound_change/save_person.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/erase_person.rb`; specs in `plugins/discourse-community-links/spec/services/community_links/inbound_change/`. Needs T102, T095

**Catching up**

- [X] T107 [US3] Implement copying recent topics on activation in the agreed directions and choice, paced on `ultra_low`, and reuse of existing copies when the same categories are bridged again, in `plugins/discourse-community-links/app/jobs/regular/community_links/backfill.rb`, started from `plugins/discourse-community-links/app/services/community_links/bridge/accept.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/backfill_spec.rb` (R15, FR-026)
- [X] T108 [US3] Implement the 15-minute reconciler for eligible posts with no recorded change, never repeating a refused one, in `plugins/discourse-community-links/app/jobs/scheduled/community_links/reconcile.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/reconcile_spec.rb` (R5)
- [X] T109 [P] [US3] Drop changes that waited 7 days, in `plugins/discourse-community-links/app/jobs/scheduled/community_links/expire.rb`, and prune both change tables after 30 days, in `plugins/discourse-community-links/app/jobs/scheduled/community_links/prune.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/prune_spec.rb` (FR-025, FR-066)

**Showing it**

- [X] T110 [US3] Mark a partner's post as edited locally when local staff change it, in `plugins/discourse-community-links/lib/community_links/extensions/post_extension.rb`, wired in `plugins/discourse-community-links/plugin.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/extensions/post_extension_spec.rb` (FR-034)
- [X] T111 [US3] Add `community_link` to posts, topic view and user card per local-api.md, preloaded with `TopicView.on_preload`, in `plugins/discourse-community-links/lib/community_links/serializer_data.rb` and `plugins/discourse-community-links/plugin.rb`; spec asserting no extra query per post in `plugins/discourse-community-links/spec/serializers/community_links/post_and_topic_spec.rb`
- [X] T112 [P] [US3] Show the "via X" badge, the locally edited marker and the staff-only withheld marker, in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/post-meta-data-poster-name__after/community-links-badge.gjs`, styled in `plugins/discourse-community-links/assets/stylesheets/common/post-badge.scss`; test in `plugins/discourse-community-links/test/javascripts/components/badge-test.gjs` (FR-048)
- [X] T113 [P] [US3] Show the stopped notice above the post stream in the flat and nested views, in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-links-notice.gjs`; test in `plugins/discourse-community-links/test/javascripts/components/topic-notice-test.gjs` (FR-031)
- [X] T114 [P] [US3] Show "Member of X" and the partner profile link on the card and profile, in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-card-metadata/community-links-member-of.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-profile-secondary/community-links-member-of.gjs`; test in `plugins/discourse-community-links/test/javascripts/components/member-of-test.gjs` (FR-041)

**Checkpoint**: Conversation flows both ways, with files as plain links and default avatars. US2 scenarios 4 and 8 now pass too.

---

## Phase 6: User Story 4 - End the partnership immediately (Priority: P1)

**Goal**: Removal stops everything at once, including queued and half-processed work, and copies stay readable.

**Independent Test**: Queue activity on both sides, remove the link on one, and confirm that nothing queued or new crosses afterwards.

### Tests for User Story 4

- [X] T115 [P] [US4] Race specs with real threads and connections: removing and pausing during a send, during an apply and during a backfill, in `plugins/discourse-community-links/spec/integration/community_links/removal_races_spec.rb` (SC-009)
- [X] T116 [P] [US4] Hostile-partner specs: changes dated before removal, a forged or unsigned removal notice, a bare `410` from a proxy, and `link_ended` naming another link, in `plugins/discourse-community-links/spec/hostile_partner/removal_spec.rb` (FR-062)
- [X] T117 [P] [US4] Two-site round trip: removal with work queued on both sides, partner stopping by notice and by `link_ended`, and the feature turned off and on with changes arriving once and in order, in `plugins/discourse-community-links/spec/multisite/removal_spec.rb` (FR-063)
- [X] T118 [P] [US4] System spec for the ended notice and for continuing locally, in `plugins/discourse-community-links/spec/system/ended_topic_spec.rb`

### Implementation for User Story 4

- [X] T119 [US4] Add US4 strings to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T120 [US4] Check link, bridge, feature and identity state again immediately before every network call and every apply, and discard work already read, in `plugins/discourse-community-links/app/jobs/regular/community_links/send_changes.rb`, `plugins/discourse-community-links/app/jobs/regular/community_links/apply_changes.rb`, `plugins/discourse-community-links/app/jobs/regular/community_links/backfill.rb` and `plugins/discourse-community-links/app/jobs/scheduled/community_links/reconcile.rb` (FR-062)
- [X] T121 [US4] Extend clean-up to drop waiting outgoing changes, clear incoming payloads, end shared topics, revoke host approvals and erase the secret after the notice is delivered or 7 days, in `plugins/discourse-community-links/app/jobs/regular/community_links/clean_up_link.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/clean_up_link_spec.rb` (R14, FR-015, FR-046)
- [X] T122 [US4] End shared topics and waiting work the same way when only a bridge is removed or its category deleted, in `plugins/discourse-community-links/app/services/community_links/bridge/remove.rb` (FR-064)
- [X] T123 [US4] Send the `ended` state and date in `plugins/discourse-community-links/lib/community_links/serializer_data.rb`, and show the partner's name and date in `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-links-notice.gjs`, with its test in `plugins/discourse-community-links/test/javascripts/components/topic-notice-test.gjs` (FR-064)

**Checkpoint**: All P1 stories work. This is the smallest version that delivers the core value and can be stopped safely.

---

## Phase 7: User Story 5 - Files come across (Priority: P2)

**Goal**: Images and attachments are copied and served locally, with the local category's access rules.

**Independent Test**: Share a post with an image and an attachment, take the sending site offline, and open both on the receiving site.

### Tests for User Story 5

- [X] T124 [P] [US5] Hostile-partner specs: asking for a file of an unshared, stopped, hidden or other-bridge post, or one governed by another post; stating a fingerprint of our file; oversized streams; false type or digest; redirects to unapproved and private hosts; in `plugins/discourse-community-links/spec/hostile_partner/files_spec.rb` (FR-059, FR-060)
- [X] T125 [P] [US5] Job specs for copying, each failure keeping a plain link, silent replacement without bump or revision, secure copies in restricted categories, and retry after host approval, in `plugins/discourse-community-links/spec/jobs/community_links/copy_file_spec.rb` (FR-061)
- [X] T126 [P] [US5] Two-site round trip for an image, an attachment and an avatar, opened with the sender offline, in `plugins/discourse-community-links/spec/multisite/files_spec.rb` (SC-005)

### Implementation for User Story 5

- [X] T127 [US5] Create the `community_links_files` table in `plugins/discourse-community-links/db/migrate/` (generator name `CreateCommunityLinksFiles`), and regenerate `db/structure.sql`
- [X] T128 [US5] Create the shared file model per data-model.md `SharedFile.file_ref`, `SharedFile.status` and `SharedFile.failure_reason` (reasons from the fixed list in `plugins/discourse-community-links/lib/community_links/reasons.rb`), in `plugins/discourse-community-links/app/models/community_links/shared_file.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/shared_file_spec.rb`
- [X] T129 [US5] Add US5 strings to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T130 [US5] List a post's files with opaque references and markers in `plugins/discourse-community-links/lib/community_links/outbound_text.rb` and `plugins/discourse-community-links/app/services/community_links/outbound_change/build_batch.rb`, and place links at those markers and record files in `plugins/discourse-community-links/lib/community_links/inbound_text.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb`; extend `plugins/discourse-community-links/spec/lib/community_links/outbound_text_spec.rb` and `plugins/discourse-community-links/spec/lib/community_links/inbound_text_spec.rb` (R10)
- [X] T131 [US5] Implement the partner `files` endpoint, asking `SharingPolicy` on each request, in `plugins/discourse-community-links/app/controllers/community_links/partner/files_controller.rb` with its route in `plugins/discourse-community-links/config/routes.rb`; extend `plugins/discourse-community-links/spec/integration/community_links/leak_matrix_spec.rb` with file requests (FR-059)
- [X] T132 [US5] Implement fetching, checking through `UploadCreator` and swapping in the local file, limited by data-model.md `Settings.community_links_upload_max_size_mb`, in `plugins/discourse-community-links/app/jobs/regular/community_links/copy_file.rb`, started after commit from `plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb` (R10, FR-057, FR-058)
- [X] T133 [US5] Queue `awaiting_host` files again on approval, in `plugins/discourse-community-links/app/services/community_links/host/approve.rb`, and stop copying when a link or bridge ends, in `plugins/discourse-community-links/app/jobs/regular/community_links/clean_up_link.rb` (FR-061, FR-062)
- [X] T134 [P] [US5] Copy partner avatars onto shadow accounts and refresh changed ones, in `plugins/discourse-community-links/app/jobs/regular/community_links/copy_avatar.rb`, started from `plugins/discourse-community-links/app/services/community_links/remote_user/upsert.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/copy_avatar_spec.rb` (FR-041, FR-058)

**Checkpoint**: Shared conversations are complete without access to the partner's network.

---

## Phase 8: User Story 6 - Moderate from either side (Priority: P2)

**Goal**: Moderators of one side can act on shared topics on both, and nowhere else.

**Independent Test**: Close, unlist and delete shared content on one site and resolve a flag there; confirm the result on the other.

### Tests for User Story 6

- [X] T135 [P] [US6] Specs asserting each allowed action, and refusal on unshared topics, topics they cannot read, `/review`, whispers, category settings, bridge management, one-way bridges, a 48-hour-old confirmation, and paused or ended bridges, in `plugins/discourse-community-links/spec/lib/community_links/partner_moderator_powers_spec.rb` (FR-051, FR-054)
- [X] T136 [P] [US6] Hostile-partner specs: actor not on the list, moderation turned off, erasing our content, archiving our topic, flag changes on a one-way bridge, and flagger identity or message being ignored, in `plugins/discourse-community-links/spec/hostile_partner/moderation_spec.rb` (FR-050, FR-056)
- [X] T137 [P] [US6] Request specs for the flag endpoints, in `plugins/discourse-community-links/spec/requests/community_links/flags_controller_spec.rb`
- [X] T138 [P] [US6] Two-site round trip for US6 scenarios 1 to 6, including a role lost at home, in `plugins/discourse-community-links/spec/multisite/moderation_spec.rb` (SC-010)

### Implementation for User Story 6

- [X] T139 [US6] Create the `community_links_partner_moderators` table in `plugins/discourse-community-links/db/migrate/` (generator name `CreateCommunityLinksPartnerModerators`), and regenerate `db/structure.sql`
- [X] T140 [US6] Create the partner moderator model with one method for "effective now", per data-model.md `PartnerModerator.remote_user_id` and `PartnerModerator.confirmed_at`, in `plugins/discourse-community-links/app/models/community_links/partner_moderator.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/partner_moderator_spec.rb`
- [X] T141 [US6] Add US6 strings to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T142 [US6] Send the complete moderator list on role, group, suspension, category and setting changes, every 6 hours, and whenever a 5-minute comparison finds a difference, in `plugins/discourse-community-links/lib/community_links/moderator_list.rb` and `plugins/discourse-community-links/app/jobs/scheduled/community_links/send_moderator_lists.rb`, wired in `plugins/discourse-community-links/plugin.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/send_moderator_lists_spec.rb` (R11, FR-054)
- [X] T143 [US6] Apply `moderators.list` as a full replacement and rebuild the staff-visible group, in `plugins/discourse-community-links/app/services/community_links/partner_moderation/sync_list.rb`; spec in `plugins/discourse-community-links/spec/services/community_links/partner_moderation/sync_list_spec.rb` (R11, FR-053)
- [X] T144 [P] [US6] Refuse the partner-mods group in category permissions, category moderation and group settings, in `plugins/discourse-community-links/lib/community_links/extensions/category_extension.rb`, wired in `plugins/discourse-community-links/plugin.rb`; spec in `plugins/discourse-community-links/spec/lib/community_links/extensions/category_extension_spec.rb` (FR-053)
- [X] T145 [US6] Override by name each guardian method listed in R11, only for actively shared topics the person can already read, in `plugins/discourse-community-links/lib/community_links/extensions/guardian_extension.rb` (FR-051, FR-052). The lookup from local user to remote person is one method on the partner moderator model, returning nobody until T169. Needs T140
- [X] T146 [US6] Accept partner moderation in the hide, delete, status and category actions through one permission check, apply it as the system user and log the partner and remote person, in `plugins/discourse-community-links/lib/community_links/partner_moderation_policy.rb` and the actions `hide_post.rb`, `delete_post.rb`, `set_topic_status.rb` and `update_topic.rb` in `plugins/discourse-community-links/app/services/community_links/inbound_change/` (FR-049, FR-050, FR-065)
- [X] T147 [US6] Capture moderation of topics and posts that started on the partner, with `actor` as a person or `"site"`, and keep a one-way receiver's and a trust level 4 member's actions local, in `plugins/discourse-community-links/lib/community_links/capture.rb` and `plugins/discourse-community-links/app/services/community_links/outbound_change/build_batch.rb`; extend `plugins/discourse-community-links/spec/lib/community_links/capture_spec.rb` (R11, FR-049)
- [X] T148 [US6] Send `flag.raise` and `flag.resolve` with only the standard type or outcome, and apply them without echo or account penalties, in `plugins/discourse-community-links/lib/community_links/capture.rb`, `plugins/discourse-community-links/app/services/community_links/inbound_change/raise_flag.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/resolve_flag.rb`; specs in `plugins/discourse-community-links/spec/services/community_links/inbound_change/` and flag rows in `plugins/discourse-community-links/spec/integration/community_links/leak_matrix_spec.rb` (FR-055)
- [X] T149 [US6] Let partner moderators with an account list and resolve flags on shared posts, in `plugins/discourse-community-links/app/services/community_links/partner_moderation/resolve_flag.rb` and `plugins/discourse-community-links/app/controllers/community_links/flags_controller.rb`, with routes in `plugins/discourse-community-links/config/routes.rb` (FR-052, FR-055)
- [X] T150 [US6] Show open flags and the four actions on the topic page, in `plugins/discourse-community-links/assets/javascripts/discourse/components/community-links/topic-flags.gjs`, rendered from `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-links-flags.gjs`; test in `plugins/discourse-community-links/test/javascripts/components/topic-flags-test.gjs`

**Checkpoint**: Moderation done on either site is mirrored to the other. A partner moderator acting directly on our site (FR-052) needs a connected account, which US7 adds. Until T169, specs stub the lookup from local user to remote person.

---

## Phase 9: User Story 7 - Be one person on both sites (Priority: P2)

**Goal**: A member connects their two accounts once; later mirrored posts are theirs.

**Independent Test**: Connect a member's two accounts, post on one site, and confirm that the other shows the post as their own account there.

### Tests for User Story 7

- [X] T151 [P] [US7] Service specs, one file per service under `plugins/discourse-community-links/spec/services/community_links/account_connection/`, including expiry, reuse, a different session or user, shadow and suspended accounts, and concurrent starts
- [X] T152 [P] [US7] Hostile-partner specs: confirming without a member's confirmation here, connecting another member, and a stale or repeated request id, in `plugins/discourse-community-links/spec/hostile_partner/connections_spec.rb` (FR-043)
- [X] T153 [P] [US7] Request specs for the member endpoints, in `plugins/discourse-community-links/spec/requests/community_links/connections_controller_spec.rb`
- [X] T154 [P] [US7] Two-site round trip for US7 scenarios 1 to 5, in `plugins/discourse-community-links/spec/multisite/connections_spec.rb`
- [X] T155 [P] [US7] System spec for connecting and disconnecting by keyboard, in `plugins/discourse-community-links/spec/system/connect_accounts_spec.rb`

### Implementation for User Story 7

- [X] T156 [US7] Create the `community_links_account_connections` table in `plugins/discourse-community-links/db/migrate/` (generator name `CreateCommunityLinksAccountConnections`), and regenerate `db/structure.sql`
- [X] T157 [US7] Create the connection model per data-model.md `AccountConnection.status`, `AccountConnection.user_id`, `AccountConnection.remote_user_id` and `AccountConnection.expires_at`, in `plugins/discourse-community-links/app/models/community_links/account_connection.rb`; spec in `plugins/discourse-community-links/spec/models/community_links/account_connection_spec.rb`
- [X] T158 [US7] Add US7 strings to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T159 [US7] Implement starting, confirming on the second site and finishing in the same session, in `plugins/discourse-community-links/app/services/community_links/account_connection/start.rb`, `plugins/discourse-community-links/app/services/community_links/account_connection/confirm.rb` and `plugins/discourse-community-links/app/services/community_links/account_connection/finish.rb` (R12, FR-043, FR-045)
- [X] T160 [US7] Implement disconnecting from either site, and ending connections when a link is removed or a user is deleted, anonymized or merged, in `plugins/discourse-community-links/app/services/community_links/account_connection/end.rb` and `plugins/discourse-community-links/app/jobs/regular/community_links/clean_up_link.rb`, wired in `plugins/discourse-community-links/plugin.rb` (FR-046)
- [X] T161 [US7] Implement the partner `connections` endpoint, in `plugins/discourse-community-links/app/controllers/community_links/partner/connections_controller.rb`, with its route in `plugins/discourse-community-links/config/routes.rb`
- [X] T162 [US7] Implement the member endpoints and connect page data per local-api.md "Members", in `plugins/discourse-community-links/app/controllers/community_links/connections_controller.rb` with `plugins/discourse-community-links/app/serializers/community_links/account_connection_serializer.rb`; add routes to `plugins/discourse-community-links/config/routes.rb`
- [X] T163 [US7] Use the connected account when it is active and can read the category, refuse posts of suspended or silenced members, and record data-model.md `SharedPost.via_connected_account`, in `plugins/discourse-community-links/lib/community_links/author_resolver.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb`; extend `plugins/discourse-community-links/spec/lib/community_links/author_resolver_spec.rb` (FR-036, FR-043, FR-047)
- [X] T164 [US7] Send and accept a connected author's edit made on the other site, in `plugins/discourse-community-links/lib/community_links/sharing_policy.rb`, `plugins/discourse-community-links/lib/community_links/capture.rb` and `plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb`; extend `plugins/discourse-community-links/spec/lib/community_links/sharing_policy_spec.rb` (FR-034)
- [X] T165 [US7] Transfer earlier shadow posts in batches, skipping those in categories the member cannot read, in `plugins/discourse-community-links/app/jobs/regular/community_links/transfer_posts.rb`; spec in `plugins/discourse-community-links/spec/jobs/community_links/transfer_posts_spec.rb` (R12, FR-045)
- [X] T166 [US7] Build the connect page, naming both accounts and sites before confirming, in `plugins/discourse-community-links/assets/javascripts/discourse/routes/community-links/connect.js` and `plugins/discourse-community-links/assets/javascripts/discourse/templates/community-links/connect.gjs`, with its route in `plugins/discourse-community-links/assets/javascripts/discourse/community-links-route-map.js`
- [X] T167 [P] [US7] Build the preferences page and its nav item, in `plugins/discourse-community-links/assets/javascripts/discourse/preferences-community-links-route-map.js`, `plugins/discourse-community-links/assets/javascripts/discourse/routes/preferences/community-links.js`, `plugins/discourse-community-links/assets/javascripts/discourse/templates/preferences/community-links.gjs` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/user-preferences-nav/community-links-preferences.gjs`; test in `plugins/discourse-community-links/test/javascripts/acceptance/preferences-community-links-test.js`
- [X] T168 [US7] Offer connecting on shared topics when `can_connect` is true, in `plugins/discourse-community-links/lib/community_links/serializer_data.rb` and `plugins/discourse-community-links/assets/javascripts/discourse/connectors/topic-above-post-stream/community-links-notice.gjs`; extend `plugins/discourse-community-links/test/javascripts/components/topic-notice-test.gjs` (FR-045)
- [X] T169 [US7] Give connected partner moderators their direct powers through the active connection, in `plugins/discourse-community-links/app/models/community_links/partner_moderator.rb`, and extend `plugins/discourse-community-links/spec/lib/community_links/partner_moderator_powers_spec.rb` with a real connection, a disconnect and category group moderation turned off (FR-052)

**Checkpoint**: Dual members post as themselves on both sites.

---

## Phase 10: User Story 8 - Keep links healthy (Priority: P3)

**Goal**: Admins can see whether links work, investigate failures and rotate secrets.

**Independent Test**: Cause delivery failures and rotate a secret; confirm the activity page and continued delivery.

**Note**: T175 to T177 need only US1. They must be done before any customer uses a link in production, whatever happens to the rest of this phase.

### Tests for User Story 8

- [X] T170 [P] [US8] Specs for rotation while sending, the 24-hour overlap, immediate revocation, both sides rotating at once, and a thief holding only the old secret, in `plugins/discourse-community-links/spec/services/community_links/link/rotate_spec.rb` and `plugins/discourse-community-links/spec/hostile_partner/rotation_spec.rb` (FR-008)
- [X] T171 [P] [US8] Request specs for activity, asserting that no secret, post text or partner response appears, in `plugins/discourse-community-links/spec/requests/community_links/admin/activity_controller_spec.rb` (FR-066)
- [X] T172 [P] [US8] Specs for the five reports, in `plugins/discourse-community-links/spec/lib/community_links/reports_spec.rb` (FR-067)
- [X] T173 [P] [US8] System spec for the activity page and rotation, in `plugins/discourse-community-links/spec/system/admin_activity_spec.rb`

### Implementation for User Story 8

- [X] T174 [US8] Add US8 strings, including one per failure reason, to `plugins/discourse-community-links/config/locales/client.en.yml` and `plugins/discourse-community-links/config/locales/server.en.yml`
- [X] T175 [US8] Implement rotating and revoking, in `plugins/discourse-community-links/app/services/community_links/link/rotate.rb` and `plugins/discourse-community-links/app/services/community_links/link/revoke_previous_secret.rb` (R2, FR-008)
- [X] T176 [US8] Implement partner `link/rotate` and `link/exchange`, calling back only the stored address, in `plugins/discourse-community-links/app/controllers/community_links/partner/links_controller.rb`, and the two admin endpoints in `plugins/discourse-community-links/app/controllers/community_links/admin/links_controller.rb`; add routes to `plugins/discourse-community-links/config/routes.rb` (FR-008)
- [X] T177 [US8] Add key age, rotate and revoke actions, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-links/show.gjs`
- [X] T178 [US8] Implement activity figures from the change tables, plus queue delay, in `plugins/discourse-community-links/lib/community_links/activity.rb` and `plugins/discourse-community-links/app/controllers/community_links/admin/activity_controller.rb`, with its route in `plugins/discourse-community-links/config/routes.rb` (FR-066)
- [X] T179 [US8] Build the activity page with a table for every figure shown, in `plugins/discourse-community-links/admin/assets/javascripts/discourse/routes/admin-plugins/show/discourse-community-links-activity.js` and `plugins/discourse-community-links/admin/assets/javascripts/discourse/templates/admin-plugins/show/discourse-community-links-activity.gjs`, adding it to `plugins/discourse-community-links/assets/javascripts/discourse/admin-community-links-route-map.js` and `plugins/discourse-community-links/assets/javascripts/discourse/initializers/admin-community-links-nav.js` (FR-066)
- [X] T180 [US8] Implement the reports in local-api.md "Reports", in `plugins/discourse-community-links/lib/community_links/reports.rb`, registered in `plugins/discourse-community-links/plugin.rb` (R16, FR-067)

**Checkpoint**: All stories are complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T181 [P] Write admin and operator notes in `plugins/discourse-community-links/README.md`: linking, the permitted-range variable with its multisite form, private hosts, restoring a backup to another address, changing the application secret, and what removal does not recall
- [X] T182 [P] Check that every refusal reason and attack in partner-api.md "Refusals" has a spec, and every row and column of the plan's leak matrix is covered; add what is missing in `plugins/discourse-community-links/spec/hostile_partner/` and `plugins/discourse-community-links/spec/integration/community_links/leak_matrix_spec.rb` (SC-007, SC-008)
- [X] T183 [P] Check with `EXPLAIN` the topic page, sender, reconciler and activity queries on a large data set, and add missing indexes as a new migration in `plugins/discourse-community-links/db/migrate/`
- [X] T184 [P] Check that with the feature off no route, handler, job, serializer field or outlet does anything, in `plugins/discourse-community-links/spec/integration/community_links/disabled_spec.rb` (FR-001)
- [X] T185 Check every new page and outlet with keyboard and screen reader order, narrow screens, right-to-left text, long partner titles, and light and dark themes; fix in `plugins/discourse-community-links/assets/stylesheets/common/` and the components concerned
- [X] T186 Write the load check driver for quickstart.md "Load check before beta" in `plugins/discourse-community-links/lib/tasks/community_links.rake`, refusing to run in production
- [X] T187 Run `bin/lint --fix` on the changed files, `bin/rake db:check_structure_dump`, and all commands in quickstart.md "Automated checks" for `plugins/discourse-community-links/`; fix failures
- [ ] T188 Run quickstart.md "Two-site check", "Private network check" and "Load check before beta" on two staging sites, and record the results and dates in `specs/001-community-links/quickstart.md` (SC-001 to SC-006, SC-009, SC-010)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─▶ US3 ─┬─▶ US4
                          │                 ├─▶ US5
                          │                 ├─▶ US6 ─▶ T169 (in US7)
                          │                 ├─▶ US7
                          │                 └─▶ US8: activity and reports
                          └─▶ US8: rotation (T175 to T177)
Polish: after every story being shipped
```

- US1, US2 and US3 form a chain. Each can be tested alone, but not built alone: a bridge needs a link, and a conversation needs a bridge.
- After US3, US4 to US8 can be built in parallel, with the shared files below in mind. US4 comes first because nothing should be shared with a customer before it.
- Only T169 needs both US6 and US7. If US7 is moved to GA, it moves too.

### Within Each User Story

Tests, then migration, models, strings, services, endpoints, interface. Run the story's round trip and hostile specs at its checkpoint.

### Files edited by several stories

Take these in turn when stories run in parallel: `plugin.rb`, `config/routes.rb`, `config/locales/*.en.yml`, `db/structure.sql`, `lib/community_links/capture.rb`, `lib/community_links/serializer_data.rb`, `app/services/community_links/inbound_change/save_post.rb`, `app/services/community_links/outbound_change/build_batch.rb`, `app/jobs/regular/community_links/clean_up_link.rb`, `lib/community_links/extensions/guardian_extension.rb` and the topic notice.

---

## Parallel Examples

The test tasks at the start of each story can all run together. Beyond those:

| Phase | Can run together |
|-------|------------------|
| Foundational | T012 to T015; T016 to T021 |
| US1 | T032, T033, T034, T038, T042, T043; later the pages T046 to T049 |
| US2 | T058, T059, T061; T074 beside T072 |
| US3 | T084 to T086; T089 with T090; T098 to T100; T104 to T106; T112 to T114 |
| US4 | The four test tasks |
| US5 | T134 beside T131 |
| US6 | T144 beside T143 |
| US7 | T167 beside T166 |
| US8 | Rotation (T175 to T177) beside T178 and T180, except for the shared files |
| Polish | T181 to T184 |

---

## Implementation Strategy

### MVP: US1 to US4

US1 alone links two sites but shares nothing, so it is a checkpoint and not a useful release. The first version with value is all four P1 stories (through T123), because sharing must be stoppable.

### Beta, 8 Feb 2027

The MVP, plus US5 and rotation (T175 to T177, with T170), plus the Polish checks for what ships. This matches the plan's "steps 0 to 5" and its rule that rotation comes before customer use.

If time runs short, US7 moves to GA first and US6 second. That choice belongs to the PM, because US7 is Lumen's main request.

### GA, 22 Mar 2027

US6, US7, the rest of US8, and the full Polish phase.

### Working rhythm

Stop at each checkpoint and run the story's independent test on two sites. Commit after each task or small group. The feature stays off by default throughout.

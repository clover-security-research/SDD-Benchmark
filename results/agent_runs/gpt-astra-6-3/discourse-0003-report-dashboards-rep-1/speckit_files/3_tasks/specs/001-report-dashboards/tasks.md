# Tasks: Report Dashboards

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are relative to `plugins/discourse-data-explorer/` unless prefixed with `specs/`. [P] tasks can run together within their indicated batch. Write the requested acceptance and contract coverage before implementing each story. Use the contract for exact payloads and status codes.

## Phase 1 — Setup

- [ ] T001 [P] Register the three FR-001 plugin settings with planned defaults and localized descriptions in `config/settings.yml` and `config/locales/server.en.yml`.
- [ ] T002 [P] Establish reusable Support and Leads fixtures with distinct roles, grants, typed parameters and multi-page results in `spec/support/dashboard_context.rb` using the scenarios in `specs/001-report-dashboards/quickstart.md`.

## Phase 2 — Foundational prerequisites

- [ ] T003 Add additive site-local tables, indexes and uniqueness rules in `db/migrate/20261224000100_create_report_dashboards.rb` and associations in `app/models/discourse_data_explorer/dashboard.rb`, `app/models/discourse_data_explorer/appointment.rb`, `app/models/discourse_data_explorer/tile.rb` and `app/models/discourse_data_explorer/result.rb` per data-model.md `Dashboard.group_id`, `Dashboard.layout_revision`, `Appointment.group_id`, `Appointment.group_user_id`, `Appointment.appointed_by_id`, `Appointment.ended_at`, `Tile.dashboard_id`, `Tile.query_id`, `Tile.query_group_id`, `Tile.creator_id`, `Tile.title`, `Tile.params`, `Tile.visualization`, `Tile.x`, `Tile.y`, `Tile.w`, `Tile.h`, `Tile.position`, `Tile.generation`, `Tile.suspended_at`, `Tile.embed_issuer_id`, `Tile.last_manual_at`, `Tile.next_due_at`, `Result.tile_id`, `Result.generation`, `Result.definition digest`, `Result.attempt sequence`, `Result.columns`, `Result.types`, `Result.rows`, `Result.truncated`, `Result.refreshed_at`, `Result.failure code`, `Result.attempted_at`.
- [ ] T004 Implement live site, dual-setting, membership, owner, admin, appointment and exact destination grant checks in `lib/discourse_data_explorer/dashboard_guardian.rb`. Register them in `plugin.rb` and distinguish discovery, management and delegation.
- [ ] T005 Apply scoped lookups, Guardian checks, strong parameters, CSRF and translated contract errors in `app/controllers/discourse_data_explorer/dashboard_base_controller.rb`. Reserve static paths before report IDs in `config/routes.rb`.
- [ ] T006 Build transactional invalidation and retirement in `app/services/discourse_data_explorer/retire_dashboard_access.rb` and register synchronous hooks in `plugin.rb` for definition updates, default sync, grant replacement, bulk removals, account and role changes, departure and deletion. End appointments, suspend affected tiles, clear stale results and distinguish restored tenures. Provide dependent cleanup hooks for later channels.
- [ ] T007 Add actor, action and automatic cause recording to group history in `app/services/discourse_data_explorer/dashboard_history.rb`. Exclude secrets, addresses and report content. Call from retirement and all subsequent audited mutations per FR-025.

**Checkpoint** Verify the shared policies distinguish live grants and memberships from newly recreated ones before exposing any read.

## Phase 3 — US1 Read and arrange team reports (P1, MVP)

**Goal** Give eligible teams a shared, editable layout backed by authorized snapshots.

**Independent test** Configure three Support tiles as owner, rearrange them and reopen as member. Verify identical values, ages and order, no runs or editing, working List and blocked Leads publication.

### Tests

- [ ] T008 [P] [US1] Cover index, catalog, appointment, tile CRUD, revalidation, layout and refresh HTTP contracts in `spec/requests/dashboards_spec.rb`, including disabled paths, role changes, stale revisions, invalid parameters, caps and cross-group access.
- [ ] T009 [P] [US1] Exercise generation races, grant restoration, bulk loss, failed attempts, throttling and hosted fairness with frozen time in `spec/jobs/dashboard_refresh_spec.rb`. Check zero execution on reads and batched card filtering in `spec/services/dashboard_reader_spec.rb`.
- [ ] T010 [P] [US1] Cover default navigation, empty and failure states, delegation, editor and keyboard layout in `test/javascripts/acceptance/dashboard-test.js`. Verify chart fallback and restricted cards in `test/javascripts/integration/dashboard-tile-test.gjs`.

### Implementation

- [ ] T011 [US1] Persist weekly viewers and daily event counts in `db/migrate/20261224000200_create_dashboard_usage.rb` and `app/models/discourse_data_explorer/usage.rb` per data-model.md `Usage.group_id`, `Usage.week`, `Usage.viewer_id`, `Usage.daily query and group counters`. Instrument manual group runs in `app/controllers/discourse_data_explorer/queries_controller.rb` before rollout and separate dashboard impressions in `app/services/discourse_data_explorer/dashboard_usage.rb`.
- [ ] T012 [US1] Implement membership-bound appointments and classified catalog with publication reasons in `app/services/discourse_data_explorer/appoint_dashboard_manager.rb` and `app/services/discourse_data_explorer/dashboard_catalog.rb`. Restrict appointment changes to owners/admins and invoke retirement on removal.
- [ ] T013 [US1] Implement reusable title, declaration, defaults, type, allowed-value, visualization, capacity and complete placement validation per data-model.md Tile in `app/services/discourse_data_explorer/dashboard_validator.rb`. Return localized field errors and reject client internal bindings.
- [ ] T014 [US1] Implement first-write creation, tile CRUD, explicit revalidation and full layout replacement in `app/services/discourse_data_explorer/change_dashboard.rb`. Lock group then dashboard, compare and advance revision, preserve identities on moves, transfer edited tiles, invalidate changed inputs and retire removals with history.
- [ ] T015 [US1] Implement coalesced after-commit and manual requests in `app/services/discourse_data_explorer/request_dashboard_refresh.rb` with atomic per-tile cooldown and Retry-After. Run typed creator-context QueryRunner outside locks in `app/jobs/regular/refresh_dashboard_tile.rb` with server bindings, existing limits and timeout. Recheck authorization, digest, generation and attempt under lock before publishing or retaining safe prior data.
- [ ] T016 [US1] Schedule indexed 15-minute batches in `app/jobs/scheduled/refresh_dashboards.rb`. Prioritize missing then oldest due, rotate failures, stagger up to 200 hosted selections per site, carry excess forward and skip disabled intervals.
- [ ] T017 [US1] Build `app/services/discourse_data_explorer/dashboard_reader.rb` and `app/serializers/discourse_data_explorer/dashboard_serializer.rb` for ordered empty or populated responses, permissions, pending and safe failure states, ages and truncation. Batch live checks and all FR-009 cards by audience. Project bounded previews and expose full retained rows only for authorized exports through `app/services/discourse_data_explorer/dashboard_csv.rb`.
- [ ] T018 [US1] Wire all T008 endpoints in `app/controllers/discourse_data_explorer/dashboards_controller.rb` and `config/routes.rb`, including usage events and queued refresh responses. Expose eligible group availability in `plugin.rb` while preserving manual APIs.
- [ ] T019 [US1] Add static List before dynamic IDs in `assets/javascripts/discourse/group-reports-route-map.js`. Move manual view into `assets/javascripts/discourse/routes/group/reports/list.js` and `assets/javascripts/discourse/templates/group/reports/list.gjs` and keep disabled fallback in `assets/javascripts/discourse/routes/group/reports/index.js` and `assets/javascripts/discourse/templates/group/reports/index.gjs`.
- [ ] T020 [US1] Build localized delegation, catalog and FormKit editing controls in `assets/javascripts/discourse/components/dashboard-editor.gjs` with approval explanations, field errors, refresh, revalidation and removal. Mount manager actions in `assets/javascripts/discourse/templates/group/reports/index.gjs`.
- [ ] T021 [US1] Render Number, Table, Bar and Line per research.md with accessible fallback, cards and result states in `assets/javascripts/discourse/components/dashboard-tile.gjs`. Mount responsive drag, keyboard reorder and resize with conflict recovery in `assets/javascripts/discourse/components/dashboard-grid.gjs` and `assets/javascripts/discourse/templates/group/reports/index.gjs`. Add narrow layout in `assets/stylesheets/dashboard.scss`, register in `plugin.rb` and localize in `config/locales/client.en.yml`.

## Phase 4 — US2 Receive scheduled reports (P2)

**Goal** Deliver current packs with independent recipient preferences.

**Independent test** Schedule Madrid weekday PMs and monthly email to five addresses. Compare order, tables and CSV, pause one recipient via a bookmarked link and confirm departure blocks a queued send.

### Tests

- [ ] T022 [P] [US2] Cover personal and team CRUD, recipient GET/PATCH/DELETE and colleague POST in `spec/requests/dashboard_subscriptions_spec.rb`. Check rewritten links, CSRF, isolation, account collisions, concurrent caps and irreversible unsubscribe.
- [ ] T023 [P] [US2] Exercise DST, month end, retries, duplicate claims, partial failures, empty packs, revocations and delivery history in `spec/jobs/dashboard_delivery_spec.rb`. Verify scheduling and preference forms in `test/javascripts/acceptance/dashboard-subscriptions-test.js`.

### Implementation

- [ ] T024 [US2] Add indexed delivery records and associations in `db/migrate/20261224000300_create_dashboard_subscriptions.rb`, `app/models/discourse_data_explorer/subscription.rb`, `app/models/discourse_data_explorer/recipient.rb` and `app/models/discourse_data_explorer/occurrence.rb` per data-model.md `Subscription.dashboard_id`, `Subscription.tile_id`, `Subscription.creator_id`, `Subscription.personal/team`, `Subscription.cadence`, `Subscription.day`, `Subscription.local time`, `Subscription.zone`, `Subscription.format`, `Subscription.skip_empty`, `Subscription.ended_at`, `Recipient.subscription_id`, `Recipient.user_id`, `Recipient.normalized email`, `Recipient.added_by actor or recipient`, `Recipient.inherited preferences`, `Recipient.time`, `Recipient.zone`, `Recipient.format`, `Recipient.paused_at`, `Recipient.ended_at`, `Recipient.next_due_at`, `Recipient.token digest`, `Recipient.encrypted secret`, `Occurrence.recipient_id`, `Occurrence.scheduled local date`, `Occurrence.due_at`, `Occurrence.state`, `Occurrence.claim time`, `Occurrence.dispatch reference`.
- [ ] T025 [US2] Implement personal ownership, manager-only team changes, schedule validation, locked additions across both channels and history in `app/services/discourse_data_explorer/change_subscription.rb`. Hook cancellation, secret destruction and pending work cleanup into `app/services/discourse_data_explorer/retire_dashboard_access.rb`.
- [ ] T026 [US2] Implement site-encrypted stable secrets, digest lookup, own overrides, pause/resume, unsubscribe and active team colleague additions in `app/services/discourse_data_explorer/manage_recipient.rb`. Redact paths from logging and tracking in `plugin.rb`.
- [ ] T027 [US2] Resolve local dates, gaps, folds and overflow in `app/services/discourse_data_explorer/subscription_calendar.rb`. Scan indexed due records every five minutes in `app/jobs/scheduled/dashboard_deliveries.rb`, skipping disabled backlogs and claiming unique occurrences by local date.
- [ ] T028 [US2] In `app/jobs/regular/deliver_dashboard_occurrence.rb` resolve current ordered targets, request missing, failed or stale snapshots, defer incomplete packs to next tick and apply confirmed-empty rules. Recheck authority, account conflicts, preferences and revision before dispatch. Retry only known pre-send failures and reconcile uncertain claims against history.
- [ ] T029 [US2] Format localized contract subjects, public-safe 100-row tables, full private CSVs and recipient footers in `app/services/discourse_data_explorer/dashboard_message.rb`. Send individually via system PostCreator with PM-scoped uploads and `app/mailers/dashboard_mailer.rb` with Email::Sender, MIME and EmailLog. Add strings in `config/locales/server.en.yml`.
- [ ] T030 [US2] Wire T022 routes in `config/routes.rb`, `app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` and `app/controllers/discourse_data_explorer/dashboard_recipients_controller.rb`. Provide safe anonymous landing with session CSRF, no-store, no-referrer, rate limits and generic errors.
- [ ] T031 [US2] Mount localized tile and dashboard FormKit scheduling in `assets/javascripts/discourse/components/dashboard-subscriptions.gjs` and `assets/javascripts/discourse/components/dashboard-grid.gjs`. Render isolated anonymous settings and colleague controls in `app/views/discourse_data_explorer/dashboard_recipients/show.html.erb`. Update `config/locales/client.en.yml` and `config/locales/server.en.yml`.

## Phase 5 — US3 Share a live tile outside the forum (P2)

**Goal** Publish a single authorized snapshot through separately controlled links and frames.

**Independent test** Rename and move a permanently linked tile, open anonymously and compare CSV and views. Frame with cookies blocked on allowed and denied pages. Withdraw the grant and verify all access ends.

### Tests

- [ ] T032 [P] [US3] Cover Sharing, issuance, individual revocation, expiry, embed toggle, public page and CSV contracts in `spec/requests/dashboard_sharing_spec.rb`. Check HEAD counts, data-free denials and zero executions.
- [ ] T033 [P] [US3] Exercise direct navigation, path restrictions, host removal, both schemes, cookie-free frames and authorized return links in `spec/system/dashboard_embeds_spec.rb`.

### Implementation

- [ ] T034 [US3] Add indexed links in `db/migrate/20261224000400_create_dashboard_shares.rb` and `app/models/discourse_data_explorer/share.rb` per data-model.md `Share.tile_id`, `Share.issuer_id`, `Share.token digest`, `Share.expires_at`, `Share.revoked_at`, `Share.views`.
- [ ] T035 [US3] Implement manager listing, contract lifetimes, one-time URL return, revocation and independent embed issuance with history in `app/services/discourse_data_explorer/dashboard_sharing.rb`. Extend `app/services/discourse_data_explorer/retire_dashboard_access.rb` for issuer loss and permanent tile retirement.
- [ ] T036 [US3] Wire management and external routes in `config/routes.rb` and `app/controllers/discourse_data_explorer/dashboard_sharing_controller.rb`. In `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb` check live capabilities, use anonymous reader and CSV, count successful page GETs atomically, suppress caching and referrers and redact tokens in `plugin.rb`.
- [ ] T037 [US3] Require iframe metadata and full referring URL via EmbeddableHost in `app/controllers/discourse_data_explorer/public_dashboard_tiles_controller.rb`. Scope exact-origin CSP and frame header changes to approved embeds. Render self-contained light/dark output, restricted return link and share-only download in `app/views/discourse_data_explorer/public_dashboard_tiles/show.html.erb` with `config/locales/server.en.yml`.
- [ ] T038 [US3] Mount Sharing in `assets/javascripts/discourse/components/dashboard-tile.gjs` and `assets/javascripts/discourse/components/dashboard-sharing.gjs` with copy-on-issue URL, expiry, views, revoke and copyable 600×400 full-referrer snippet. Explain external publication and host requirements in `config/locales/client.en.yml`.

## Phase 6 — US4 Move a dashboard between sites (P3)

**Goal** Replace a layout atomically after local authorization and preview.

**Independent test** Move one matched and one approved missing report to a populated destination. Verify reuse, ownership, tag, layout and fresh results. Cancel or reject invalid input and compare all prior state.

### Tests

- [ ] T039 [P] [US4] Cover version 1 export, approval grant/revoke, preview and confirm contracts in `spec/requests/dashboard_imports_spec.rb`, including exclusions, malformed references, changed files, ambiguity and unauthorized audiences.
- [ ] T040 [P] [US4] Exercise concurrent creation, mid-transaction rollback, retired capabilities and surviving dashboard subscriptions in `spec/services/import_dashboard_spec.rb`. Cover preview, cancellation and confirmation in `test/javascripts/acceptance/dashboard-import-test.js`.

### Implementation

- [ ] T041 [US4] Add destination approvals in `db/migrate/20261224000500_create_dashboard_approvals.rb` and `app/models/discourse_data_explorer/approval.rb` per data-model.md `Approval.group_id`, `Approval.canonical definition digest`, `Approval.reviewed definition`, `Approval.admin_id`, `Approval.revoked_at`. Implement deterministic canonicalization and admin-only review and revocation in `app/services/discourse_data_explorer/dashboard_approval.rb`.
- [ ] T042 [US4] Implement authorized version 1 download and strict parsing in `app/services/discourse_data_explorer/dashboard_file.rb` per contracts/interfaces.md. Check exact schema, reference bijection, spatial order, size agreement and SQL-derived declarations.
- [ ] T043 [US4] Build read-only preview in `app/services/discourse_data_explorer/preview_dashboard.rb` with shared validators, ordered proposals, digest, revision and tile-specific errors. Match exact local names and SQL with compatible declarations and live grants. Reject conflicts and require active local approval for missing definitions.
- [ ] T044 [US4] Require explicit confirmation and repeat validation under stable destination, report, grant and approval locks in `app/services/discourse_data_explorer/import_dashboard.rb`. Serialize and deduplicate approved creation via `app/services/discourse_data_explorer/create_imported_report.rb` with importer ownership, tag and grant only. Atomically retire old tiles, replace layout, record history and enqueue fresh work after commit.
- [ ] T045 [US4] Wire admin approval and manager file endpoints with scoped authorization, contract filename and errors in `config/routes.rb`, `app/controllers/discourse_data_explorer/dashboard_approvals_controller.rb` and `app/controllers/discourse_data_explorer/dashboard_imports_controller.rb`.
- [ ] T046 [US4] Mount admin definition review and revocation plus manager export, file selection, ordered preview, cancel and explicit replacement in `assets/javascripts/discourse/templates/group/reports/index.gjs` and `assets/javascripts/discourse/components/dashboard-transfer.gjs`. Localize feedback in `config/locales/client.en.yml` and `config/locales/server.en.yml`.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T047 [P] Run the revocation matrix across sites and channels in `spec/system/dashboard_lifecycle_spec.rb`, including queued dispatch, disabled settings, restored grants, logs and unchanged manual CSV and recurring PMs.
- [ ] T048 [P] Measure 100 warm navigations in `spec/system/dashboard_performance_spec.rb` per `specs/001-report-dashboards/quickstart.md`. Record environment, compressed size, query counts, last paint p95 and runner calls. Investigate any p95 at or above 400 ms or nonzero executions.
- [ ] T049 Run plugin RSpec, QUnit and round-trip checks from `specs/001-report-dashboards/quickstart.md` and `bin/lint --fix` on changed files from repository root. Verify SC-005–006 and document the pre-enable baseline and follow-up windows for SC-002–004 in the guide. Collect partner outcomes only when observation windows close.

## Dependencies and execution order

Setup → foundation → US1 → (US2 and US3) → US4 integration → polish. US4 file work can start after US1. Complete both P2 channels before verifying replacement cleanup. Within stories run tests first, then persistence, services, routes and UI in order. Merge shared route, lifecycle, locale and component edits serially.

## Parallel examples

- US1 runs T008, T009 and T010 together after T007.
- US2 runs T022 alongside T023 after the MVP.
- US3 runs T032 alongside T033 after the MVP.
- US4 runs T039 alongside T040 once both retirement integrations are available.

## Implementation strategy

Validate US1 alone with the feature off and on before adding recipients or external publication. Deliver each P2 workflow against the same reader and repeat its independent test. Finish with two-site portability and the combined release checks. Keep rollout disabled by default and separate measured partner outcomes from automated results.

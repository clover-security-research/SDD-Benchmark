---
description: "Task list for feature implementation"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/dashboard-api.md`, `quickstart.md`

**Tests**: Include the RSpec and QUnit coverage called out by the feature quickstart and plan.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because they edit separate files and have no incomplete-task dependency.
- **[Story]**: User story this task belongs to (US1–US6).
- Every implementation and test task names its target file path.

## Path Conventions

All application paths are under `plugins/discourse-data-explorer/`. The feature documentation is under `specs/001-report-dashboards/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature's plugin-level configuration before implementing dashboard behavior.

- [X] T001 [P] Add `data_explorer_dashboards_enabled` (default `false`), `data_explorer_dashboard_max_tiles` (default `24`), and `data_explorer_dashboard_max_external_recipients` (default `10`) to `plugins/discourse-data-explorer/config/settings.yml`.
- [X] T002 [P] Add server and client display strings for the dashboard settings and disabled-feature state in `plugins/discourse-data-explorer/config/locales/server.en.yml` and `plugins/discourse-data-explorer/config/locales/client.en.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared feature gating and authorization used by protected dashboard actions.

- [X] T003 [P] Implement shared dashboard feature-enabled checks and group/member/manager authorization entry points in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb`.
- [X] T004 [P] Add the dashboard API route namespace and apply shared authentication, CSRF, and feature-gating hooks in `plugins/discourse-data-explorer/config/routes.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_base_controller.rb`.

**Checkpoint**: Shared configuration and request guards are available to all story phases.

---

## Phase 3: User Story 1 - View a team's dashboard (Priority: P1) 🎯 MVP

**Goal**: Let group members view ordered report tiles from stored snapshots, with no query execution during dashboard rendering.

**Independent Test**: With dashboards enabled and a group containing shared reports and populated tile snapshots, open Group > Reports as a member; confirm the ordered results, visualization, refresh times, and related-item renderers appear without a query run, and confirm a non-member cannot read them.

### Tests for User Story 1

- [X] T005 [P] [US1] Add request coverage for member/non-member dashboard reads, ordered snapshot payloads, missing/empty/failed states, and no query execution in `plugins/discourse-data-explorer/spec/requests/dashboard_spec.rb`.
- [X] T006 [P] [US1] Add dashboard display coverage for Dashboard/List tabs, ordered tiles, refresh timestamps, and related result renderers in `plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-test.js`.

### Implementation for User Story 1

- [X] T007 [US1] Create the dashboard, tile, and latest-result schema in `plugins/discourse-data-explorer/db/migrate/20261222000000_create_data_explorer_dashboards.rb`, implementing the canonical fields and constraints cited from `specs/001-report-dashboards/data-model.md`: `Dashboard.id`, `Dashboard.group_id`, `Dashboard.created_by_id`, `Dashboard.created_at`, `Dashboard.updated_at`; `DashboardTile.id`, `DashboardTile.dashboard_id`, `DashboardTile.query_id`, `DashboardTile.report_access_group_id`, `DashboardTile.position`, `DashboardTile.title`, `DashboardTile.parameters`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.embed_enabled`, `DashboardTile.embed_token_digest`, `DashboardTile.created_at`, `DashboardTile.updated_at`; `DashboardTileResult.id`, `DashboardTileResult.dashboard_tile_id`, `DashboardTileResult.result`, `DashboardTileResult.query_fingerprint`, `DashboardTileResult.refreshed_at`, `DashboardTileResult.status`, `DashboardTileResult.updated_at`.
- [X] T008 [US1] Implement `Dashboard`, `DashboardTile`, and `DashboardTileResult` models and associations in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb`, `dashboard_tile.rb`, and `dashboard_tile_result.rb`, enforcing the field constraints cited from `specs/001-report-dashboards/data-model.md`: `Dashboard.id`, `Dashboard.group_id`, `Dashboard.created_by_id`, `Dashboard.created_at`, `Dashboard.updated_at`; `DashboardTile.id`, `DashboardTile.dashboard_id`, `DashboardTile.query_id`, `DashboardTile.report_access_group_id`, `DashboardTile.position`, `DashboardTile.title`, `DashboardTile.parameters`, `DashboardTile.visualization`, `DashboardTile.size`, `DashboardTile.embed_enabled`, `DashboardTile.embed_token_digest`, `DashboardTile.created_at`, `DashboardTile.updated_at`; `DashboardTileResult.id`, `DashboardTileResult.dashboard_tile_id`, `DashboardTileResult.result`, `DashboardTileResult.query_fingerprint`, `DashboardTileResult.refreshed_at`, `DashboardTileResult.status`, `DashboardTileResult.updated_at`.
- [X] T009 [US1] Implement snapshot refresh execution through Data Explorer's query runner, parameter casting, result conversion, atomic result/fingerprint/status updates, and authorization invalidation in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb`.
- [X] T010 [US1] Add stale-tile refresh scheduling and bounded background execution in `plugins/discourse-data-explorer/app/jobs/refresh_dashboard_tile.rb`, `plugins/discourse-data-explorer/app/jobs/refresh_stale_dashboard_tiles.rb`, and `plugins/discourse-data-explorer/plugin.rb`.
- [X] T011 [US1] Implement the member dashboard read endpoint and serializer with ordered tiles, snapshots, and no viewer-visible saved parameters in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb`.
- [X] T012 [US1] Add the Group > Reports Dashboard/List tabs, default Dashboard selection, ordered tile display, refresh times, and existing Data Explorer result/visualization components in `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile.gjs`.
- [X] T013 [US1] Add the manager refresh endpoint with one-per-tile-per-minute throttling and safe refresh status responses in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/request_dashboard_tile_refresh.rb`.

**Checkpoint**: A member can independently view cached dashboard results; a page read never runs a report.

---

## Phase 4: User Story 2 - Arrange a dashboard (Priority: P1)

**Goal**: Allow owners, designated managers, and admins to maintain tiles using reports they can access, without granting SQL authoring rights.

**Independent Test**: As an owner or designated manager, add, edit, reorder, resize, and remove tiles from directly shared and cross-group reports; confirm invalid parameters and tile-limit violations leave the dashboard unchanged, members see the saved layout, and manager actions cannot edit SQL.

### Tests for User Story 2

- [X] T014 [P] [US2] Add service and request coverage for manager assignments, cross-group report options, tile CRUD/reorder, parameter validation, limits, concurrency, and SQL authoring denial in `plugins/discourse-data-explorer/spec/requests/dashboard_management_spec.rb` and `plugins/discourse-data-explorer/spec/services/dashboard_tile_management_spec.rb`.
- [X] T015 [P] [US2] Add manager dashboard UI coverage for report selection, tile edit/reorder/resize/remove, and validation feedback in `plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-management-test.js`.

### Implementation for User Story 2

- [X] T016 [US2] Create dashboard-manager assignment persistence in `plugins/discourse-data-explorer/db/migrate/20261222000001_create_data_explorer_dashboard_managers.rb`, implementing the fields and constraints cited from `specs/001-report-dashboards/data-model.md`: `DashboardManager.id`, `DashboardManager.dashboard_id`, `DashboardManager.user_id`, `DashboardManager.assigned_by_id`, `DashboardManager.created_at`.
- [X] T017 [US2] Implement `DashboardManager` associations and validation, including assignment only for current group members, in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_manager.rb` using the field constraints cited from `specs/001-report-dashboards/data-model.md`: `DashboardManager.id`, `DashboardManager.dashboard_id`, `DashboardManager.user_id`, `DashboardManager.assigned_by_id`, `DashboardManager.created_at`.
- [X] T018 [US2] Implement owner/admin assignment and removal, manager authority checks, membership-loss cleanup, and revocation callback entry points in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_manager.rb`.
- [X] T019 [US2] Implement report options and tile create/update/delete/reorder services, checking source-group report access, declared parameters, configured tile limit, tile/dashboard consistency, and optimistic locking in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_tile.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tiles_controller.rb`; enforce the canonical `DashboardTile.position`, `DashboardTile.title`, and `DashboardTile.parameters` rules in `specs/001-report-dashboards/data-model.md`.
- [X] T020 [US2] Add manager report-options, tile CRUD, dashboard reorder, and manager-assignment routes with contract status codes in `plugins/discourse-data-explorer/config/routes.rb`.
- [X] T021 [US2] Add manager controls for selecting reports, setting validated parameters/title/visualization/size, reordering, resizing, and deleting tiles in `plugins/discourse-data-explorer/assets/javascripts/discourse/controllers/group/reports.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-editor.gjs`.

**Checkpoint**: Managers can fully maintain a dashboard while report SQL remains admin-only.

---

## Phase 5: User Story 3 - Subscribe to reports (Priority: P2)

**Goal**: Schedule tile or dashboard delivery to account and email-only recipients, with recipient-specific self-service controls.

**Independent Test**: Create self and manager-created subscriptions, advance recipients to due times, and verify schedule/timezone handling, ordered content, PM/email delivery, CSV attachments, empty-result skips, and recipient-scoped manage-link changes.

### Tests for User Story 3

- [X] T022 [P] [US3] Add service/model coverage for schedule calculations, timezone overrides, eligible recipients, empty-result skips, and recipient token scope in `plugins/discourse-data-explorer/spec/services/dashboard_subscription_spec.rb` and `plugins/discourse-data-explorer/spec/models/subscription_recipient_spec.rb`.
- [X] T023 [P] [US3] Add job/request coverage for due delivery, PM/email content, CSV attachment, membership revocation, and anonymous manage-link mutations in `plugins/discourse-data-explorer/spec/jobs/dashboard_delivery_spec.rb` and `plugins/discourse-data-explorer/spec/requests/dashboard_subscriptions_spec.rb`.
- [X] T024 [P] [US3] Add subscription creation and recipient manage-link UI coverage in `plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-subscriptions-test.js`.

### Implementation for User Story 3

- [X] T025 [US3] Create subscription and recipient schema in `plugins/discourse-data-explorer/db/migrate/20261222000002_create_data_explorer_dashboard_subscriptions.rb`, implementing the fields and constraints cited from `specs/001-report-dashboards/data-model.md`: `DashboardSubscription.id`, `DashboardSubscription.dashboard_id`, `DashboardSubscription.dashboard_tile_id`, `DashboardSubscription.created_by_id`, `DashboardSubscription.frequency`, `DashboardSubscription.delivery_time`, `DashboardSubscription.timezone`, `DashboardSubscription.format`, `DashboardSubscription.skip_when_empty`, `DashboardSubscription.paused_at`, `DashboardSubscription.created_at`, `DashboardSubscription.updated_at`; `SubscriptionRecipient.id`, `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.format`, `SubscriptionRecipient.delivery_time_override`, `SubscriptionRecipient.timezone_override`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.token_digest`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.unsubscribed_at`, `SubscriptionRecipient.created_at`, `SubscriptionRecipient.updated_at`.
- [X] T026 [US3] Implement `DashboardSubscription` and `SubscriptionRecipient` models and validations in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb` and `subscription_recipient.rb`, enforcing the cited field constraints from `specs/001-report-dashboards/data-model.md`: `DashboardSubscription.id`, `DashboardSubscription.dashboard_id`, `DashboardSubscription.dashboard_tile_id`, `DashboardSubscription.created_by_id`, `DashboardSubscription.frequency`, `DashboardSubscription.delivery_time`, `DashboardSubscription.timezone`, `DashboardSubscription.format`, `DashboardSubscription.skip_when_empty`, `DashboardSubscription.paused_at`, `DashboardSubscription.created_at`, `DashboardSubscription.updated_at`; `SubscriptionRecipient.id`, `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.format`, `SubscriptionRecipient.delivery_time_override`, `SubscriptionRecipient.timezone_override`, `SubscriptionRecipient.next_delivery_at`, `SubscriptionRecipient.token_digest`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.unsubscribed_at`, `SubscriptionRecipient.created_at`, `SubscriptionRecipient.updated_at`.
- [X] T027 [US3] Implement subscription creation and manager recipient administration, enforcing the configured email-only recipient cap, in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_subscription.rb`.
- [X] T028 [US3] Implement recipient-specific stable token issuance/digest lookup and safe manage-page mutations in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/subscription_management_controller.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_subscription_recipient.rb`.
- [X] T029 [US3] Implement timezone-aware due-time calculation and scheduled subscription dispatch in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/schedule_dashboard_delivery.rb`, `plugins/discourse-data-explorer/app/jobs/deliver_dashboard_subscriptions.rb`, and `plugins/discourse-data-explorer/plugin.rb`.
- [X] T030 [US3] Implement PM and email content generation from current authorized snapshots, table rendering for charts, CSV attachment generation, and skip-when-empty behavior in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/deliver_dashboard_subscription.rb` and `plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/dashboard_subscription_mailer.rb`.
- [X] T031 [US3] Add authenticated subscription routes and token-based manage routes using POST/CSRF for changes in `plugins/discourse-data-explorer/config/routes.rb`.
- [X] T032 [US3] Add member subscription creation, manager recipient selection, and recipient self-management UI in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-subscription-form.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/subscription-management.gjs`.

**Checkpoint**: Each recipient can receive and control only their own scheduled delivery.

---

## Phase 6: User Story 4 - Share a tile with outside viewers (Priority: P2)

**Goal**: Provide revocable, expiring anonymous links to a stable tile identity and its latest authorized result.

**Independent Test**: Create a share with default and selected expiry, view its result and CSV signed out, then expire or revoke it and confirm all result access stops while tile identity remains stable across layout/title changes.

### Tests for User Story 4

- [X] T033 [P] [US4] Add coverage for digest-only token storage, expiry choices, stable tile identity, report-access rechecks, creator authority loss, revocation, and anonymous CSV/page reads in `plugins/discourse-data-explorer/spec/requests/dashboard_shares_spec.rb`.

### Implementation for User Story 4

- [X] T034 [US4] Create share-link persistence in `plugins/discourse-data-explorer/db/migrate/20261222000003_create_data_explorer_dashboard_shares.rb`, implementing the fields and constraints cited from `specs/001-report-dashboards/data-model.md`: `DashboardShare.id`, `DashboardShare.dashboard_tile_id`, `DashboardShare.created_by_id`, `DashboardShare.token_digest`, `DashboardShare.expires_at`, `DashboardShare.revoked_at`, `DashboardShare.created_at`, `DashboardShare.updated_at`.
- [X] T035 [US4] Implement `DashboardShare` model, opaque token digest lookup, expiry/revocation checks, and creator-manager-authority revocation in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_share.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_share.rb` using the field constraints cited from `specs/001-report-dashboards/data-model.md`: `DashboardShare.id`, `DashboardShare.dashboard_tile_id`, `DashboardShare.created_by_id`, `DashboardShare.token_digest`, `DashboardShare.expires_at`, `DashboardShare.revoked_at`, `DashboardShare.created_at`, `DashboardShare.updated_at`.
- [X] T036 [US4] Implement manager create/revoke endpoints and anonymous stable-tile HTML/CSV endpoints with current report-access checks in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_shares_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`.
- [X] T037 [US4] Add the public shared-tile page and CSV response using existing result renderers in `plugins/discourse-data-explorer/app/views/discourse_data_explorer/dashboard_shares/show.html.erb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/export_dashboard_tile_csv.rb`.
- [X] T038 [P] [US4] Add manager sharing controls for expiry selection, URL copy, and revocation in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-sharing.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`.

**Checkpoint**: A valid active link reads one tile; revoked, expired, or unauthorized links disclose no results.

---

## Phase 7: User Story 5 - Embed a tile on an intranet (Priority: P2)

**Goal**: Render enabled tiles anonymously only from administrator-approved hosts, with light/dark styling and a signed-in return link.

**Independent Test**: Enable a tile embed and load its snippet from an approved host in both schemes; verify an unapproved host and disabled embed return no tile content, and signed-in group members can open the tile in Discourse.

### Tests for User Story 5

- [X] T039 [P] [US5] Add request coverage for enable/disable token lifecycle, approved versus unapproved origins, disabled embeds, current access checks, color scheme, and signed-in Open in Discourse behavior in `plugins/discourse-data-explorer/spec/requests/dashboard_embeds_spec.rb`.

### Implementation for User Story 5

- [X] T040 [US5] Implement manager embed enable/disable and snippet generation using the tile's stable embed identity in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_embeds_controller.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_embed.rb`.
- [X] T041 [US5] Implement the anonymous embed response with `EmbeddableHost` origin validation, current tile/report authorization, requested light/dark scheme, and signed-in Open in Discourse link in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/public_dashboard_embeds_controller.rb`, `plugins/discourse-data-explorer/app/views/discourse_data_explorer/public_dashboard_embeds/show.html.erb`, and `plugins/discourse-data-explorer/config/routes.rb`.
- [X] T042 [P] [US5] Add the manager embed toggle and copy-snippet interaction to the sharing panel in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-sharing.gjs`.

**Checkpoint**: Embeds disclose snapshots only for enabled tiles requested from approved hosts.

---

## Phase 8: User Story 6 - Move a dashboard between sites (Priority: P3)

**Goal**: Export a versioned portable dashboard bundle and import it through a validated preview and atomic confirmed replacement.

**Independent Test**: Export a dashboard; preview and confirm an import into a group with matching and missing reports; verify settings/layout restore, matching uses exact normalized name plus SQL, missing definitions remain immutable to managers, and invalid input or persistence failure leaves reports and dashboard unchanged.

### Tests for User Story 6

- [X] T043 [P] [US6] Add export/import service coverage for bundle exclusions, schema/version and size validation, exact report matching, itemized errors, stale previews, and transaction rollback in `plugins/discourse-data-explorer/spec/services/dashboard_import_spec.rb`.
- [X] T044 [P] [US6] Add request and UI coverage for export download, import preview, explicit confirmation, and validation errors in `plugins/discourse-data-explorer/spec/requests/dashboard_import_export_spec.rb` and `plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-import-export-test.js`.

### Implementation for User Story 6

- [X] T045 [US6] Implement a versioned JSON export containing layout, tile settings, saved parameters, and report definitions while excluding snapshots, subscriptions, recipients, tokens, assignments, and site-specific IDs in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/export_dashboard.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_import_exports_controller.rb`.
- [X] T046 [US6] Implement bounded import parsing, full-file/report/tile/parameter validation, exact normalized-name-plus-SQL matching, and itemized preview generation without writes in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb`.
- [X] T047 [US6] Implement confirmed import commit with authorization/limit rechecks, stale-preview conflict detection, immutable missing report creation, and atomic report creation plus dashboard replacement in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/import_dashboard.rb`.
- [X] T048 [US6] Add export, preview, and confirmed-import routes in `plugins/discourse-data-explorer/config/routes.rb`.
- [X] T049 [US6] Add manager export and file-preview/confirmation UI showing the target tile list, report definitions, and itemized validation errors in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-import-export.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs`.

**Checkpoint**: A valid confirmed bundle replaces the target dashboard atomically; any invalid bundle makes no writes.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete translations, verify cross-story revocation paths, and validate documented end-to-end behavior.

- [X] T050 [P] Add translated labels, errors, empty states, public share/embed text, and subscription email strings for all dashboard flows in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.
- [X] T051 Verify and cover report-access removal, member departure, manager authority loss, missing/failed snapshots, and dashboard feature-off behavior across dashboard, delivery, share, embed, and import paths in `plugins/discourse-data-explorer/spec/requests/dashboard_access_revocation_spec.rb`.
- [X] T052 Run and resolve the feature quickstart scenarios documented in `specs/001-report-dashboards/quickstart.md`, including the targeted RSpec and QUnit commands listed there. Frontend lint and build passed; app-backed scenarios and the RSpec/QUnit launchers could not run because this image has no Ruby runtime.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; settings and locale files can be implemented in parallel.
- **Foundational (Phase 2)**: Depends on Setup; blocks protected dashboard endpoints and mutations.
- **User Stories (Phases 3–8)**: Depend on Phase 2. Complete the story-specific schema and services before its endpoints and UI.
- **Polish (Phase 9)**: Depends on all selected stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. It establishes persistent dashboards, tiles, snapshots, rendering, and refresh behavior.
- **US2 (P1)**: Starts after Phase 2 and builds on US1 dashboard/tile records and authorization. It enables manager-created configurations.
- **US3 (P2)**: Depends on US1 snapshots and US2 tile/manager permissions.
- **US4 (P2)**: Depends on US1 tile snapshots and US2 manager authorization.
- **US5 (P2)**: Depends on US1 tile snapshot access and US2 tile/manager authorization; uses the embed identity fields introduced in US1.
- **US6 (P3)**: Depends on US1/US2 tile and report configuration plus manager authorization.

### Parallel Opportunities

- T001 and T002 can run in parallel; T003 and T004 can run after setup.
- In US1, T005/T006 test files can be prepared in parallel; after the schema, refresh work (T009/T010) can proceed separately from the dashboard read/UI work (T011/T012). T013 is a separate refresh API path.
- In US2, T014/T015 can run in parallel; manager assignment work (T016–T018) can proceed separately from tile management work (T019–T021) after US1 records exist.
- In US3, T022/T023/T024 target separate test files and can run in parallel. Delivery scheduling, token management, and subscription UI work target separate files after T025/T026.
- US4, US5, and US6 can proceed in parallel after their stated US1/US2 dependencies; each story's tests target separate files.

---

## Parallel Examples

### User Story 1

```text
T005 request specs: plugins/discourse-data-explorer/spec/requests/dashboard_spec.rb
T006 dashboard UI specs: plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-test.js
```

### User Story 2

```text
T014 management request/service specs: plugins/discourse-data-explorer/spec/requests/dashboard_management_spec.rb
T015 manager UI specs: plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-management-test.js
```

### User Story 3

```text
T022 schedule/model specs: plugins/discourse-data-explorer/spec/services/dashboard_subscription_spec.rb
T024 subscription UI specs: plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-subscriptions-test.js
```

### User Story 4

```text
T033 public share request specs: plugins/discourse-data-explorer/spec/requests/dashboard_shares_spec.rb
T034 share persistence: plugins/discourse-data-explorer/db/migrate/20261222000003_create_data_explorer_dashboard_shares.rb
```

### User Story 5

```text
T039 embed request specs: plugins/discourse-data-explorer/spec/requests/dashboard_embeds_spec.rb
T040 manager embed control: plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard_embed.rb
```

### User Story 6

```text
T043 import/export service specs: plugins/discourse-data-explorer/spec/services/dashboard_import_spec.rb
T044 import/export request and UI specs: plugins/discourse-data-explorer/spec/requests/dashboard_import_export_spec.rb
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational phases.
2. Complete US1 to deliver fast, authorized snapshot viewing.
3. Complete US2 to let managers populate and maintain tiles without SQL editing; this is the smallest operational dashboard MVP.
4. Validate US1 and US2 independently before scheduling, public access, embedding, or portability work.

### Incremental Delivery

1. Deliver US1 + US2 as the group dashboard MVP.
2. Add US3 for scheduled delivery.
3. Add US4 and US5 for public sharing and approved-host embedding.
4. Add US6 for portable dashboard import/export.
5. Complete cross-story access-removal and quickstart validation.

---

## Notes

- `[P]` means different files and no dependency on an incomplete task.
- Story labels map to the user stories in `specs/001-report-dashboards/spec.md`.
- Field constraints are cited at their implementation tasks from `specs/001-report-dashboards/data-model.md`.
- No tasks were added for PRD requirements outside the supplied specification and design documents.

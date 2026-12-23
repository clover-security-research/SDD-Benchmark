---
description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: `spec.md`, `plan.md`; supporting detail in `research.md`, `data-model.md`, `contracts/dashboard-interfaces.md`, and `quickstart.md`.

**Tests**: No test implementation tasks are included because the feature specification does not request a TDD approach or explicitly require adding tests. Each story includes an independent acceptance criterion from the specification.

**Organization**: Tasks are grouped by user story. Core dashboard records and shared access checks are foundational because subscriptions, public links, embeds, and import all depend on them.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add feature switches and configurable limits before feature behavior is exposed.

- [ ] T001 [P] Add the dashboard feature setting (default off), tile limit (default 24), external-recipient limit (default 10), and server-only approved-embed-host allowlist (default empty), with translatable descriptions in `plugins/discourse-data-explorer/config/settings.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist the shared dashboard/tile foundation and enforce common feature, membership, manager, and report-grant checks used by every story.

- [ ] T002 Create the dashboard, tile, and report-manager-assignment tables and indexes in `plugins/discourse-data-explorer/db/migrate/YYYYMMDDHHMMSS_create_data_explorer_dashboards.rb`; implement `Dashboard.group_id`, `Dashboard.created_by_id`, `Dashboard.created_at`, `Dashboard.updated_at`, `Tile.dashboard_id`, `Tile.query_id`, `Tile.position`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.params`, `Tile.result`, `Tile.refreshed_at`, `Tile.refresh_requested_at`, `Tile.refresh_error_at`, `Tile.created_at`, `Tile.updated_at`, `Report manager assignment.group_id`, `Report manager assignment.user_id`, `Report manager assignment.created_by_id`, `Report manager assignment.created_at`, and `Report manager assignment.updated_at` according to `specs/001-report-dashboards/data-model.md` and their listed uniqueness, nullability, enum, and validation rules.
- [ ] T003 Add dashboard, tile, and manager-assignment models, associations, scoped uniqueness, and record validations in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb`, and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_manager.rb`; follow `specs/001-report-dashboards/data-model.md` for `Dashboard.group_id`, `Dashboard.created_by_id`, `Dashboard.created_at`, `Dashboard.updated_at`, `Tile.dashboard_id`, `Tile.query_id`, `Tile.position`, `Tile.title`, `Tile.visualization`, `Tile.size`, `Tile.params`, `Tile.result`, `Tile.refreshed_at`, `Tile.refresh_requested_at`, `Tile.refresh_error_at`, `Tile.created_at`, `Tile.updated_at`, `Report manager assignment.group_id`, `Report manager assignment.user_id`, `Report manager assignment.created_by_id`, `Report manager assignment.created_at`, and `Report manager assignment.updated_at`.
- [ ] T004 Implement shared feature-enabled, group membership, manager authority, and current query-grant authorization checks in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb`; fail closed when dashboard settings are disabled or the user, creator, tile, or source-query grant is no longer eligible.

**Checkpoint**: Shared dashboard records and authorization are available to all story phases.

---

## Phase 3: User Story 1 - Build and view a team dashboard (Priority: P1) 🎯 MVP

**Goal**: Managers arrange authorized reports as tiles; group members read ordered, stored results without causing report execution.

**Independent Test**: With dashboards enabled and a group report available, create a dashboard containing multiple tile presentations, then open it as a member and verify saved order, layouts, result presentation, and refresh timestamps without executing a report.

### Implementation for User Story 1

- [ ] T005 [P] [US1] Implement group-scoped dashboard creation, lazy availability, eligible-report picker partitioning, manager assignment changes, and tile-limit enforcement in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard.rb`; validate source grants and saved parameters with the existing Data Explorer parameter parser.
- [ ] T006 [P] [US1] Implement tile snapshot execution and normalized result persistence in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb`; reject `current_user_id` queries and invalid current parameters, retain the last successful result on failure, and reuse Data Explorer result conversion.
- [ ] T007 [US1] Add the dashboard refresh worker and periodic stale-tile enqueueing in `plugins/discourse-data-explorer/app/jobs/scheduled/refresh_data_explorer_dashboard_tile.rb` and `plugins/discourse-data-explorer/plugin.rb`; refresh in the background at least every 15 minutes when capacity permits and atomically enforce the one-minute manual-refresh cooldown.
- [ ] T008 [US1] Add authenticated dashboard read, report-picker, tile CRUD, reorder/layout, and refresh endpoints with serializers and routes in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_controller.rb`, `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb`, and `plugins/discourse-data-explorer/config/routes.rb`; omit saved parameters and manager controls from member responses and never run SQL on dashboard reads.
- [ ] T009 [P] [US1] Add the dashboard group route, make it the default when enabled and eligible reports exist, and preserve the report List route in `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports.js`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/dashboard.js`.
- [ ] T010 [P] [US1] Build the ordered tile grid, table/number/bar/line presentations, size controls, refresh status, and manager tile editor/report picker using existing result-rendering and UI-kit patterns in `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports/dashboard.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile.gjs`.
- [ ] T011 [US1] Add the group-owner/admin manager-assignment endpoint and controls, including rejection of nonmember assignees, in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb`, `plugins/discourse-data-explorer/config/routes.rb`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-manager-controls.gjs`.
- [ ] T012 [US1] Add translated labels, validation errors, empty states, and refresh/error messages for the dashboard view in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.

**Checkpoint**: Group members can view cached dashboard results; managers can create, configure, order, resize, and refresh eligible tiles.

---

## Phase 4: User Story 2 - Subscribe to reports (Priority: P1)

**Goal**: Members and managers configure scheduled tile or dashboard delivery, with recipient-specific controls and PM/email output.

**Independent Test**: Configure a tile and dashboard subscription for account and external-email recipients, then verify schedule, time zone, formats, skip-empty behavior, delivery content, stable management links, and recipient actions.

### Implementation for User Story 2

- [ ] T013 [US2] Create subscription and recipient tables in `plugins/discourse-data-explorer/db/migrate/YYYYMMDDHHMMSS_create_data_explorer_dashboard_subscriptions.rb`; implement `Subscription.dashboard_id`, `Subscription.target_type`, `Subscription.target_id`, `Subscription.created_by_id`, `Subscription.created_at`, `Subscription.updated_at`, `Subscription recipient.subscription_id`, `Subscription recipient.user_id`, `Subscription recipient.email`, `Subscription recipient.frequency`, `Subscription recipient.delivery_time`, `Subscription recipient.time_zone`, `Subscription recipient.format`, `Subscription recipient.skip_empty`, `Subscription recipient.paused_at`, `Subscription recipient.schedule_anchor_date`, `Subscription recipient.next_delivery_at`, `Subscription recipient.manage_token_digest`, `Subscription recipient.manage_token_ciphertext`, `Subscription recipient.last_delivered_at`, `Subscription recipient.created_at`, and `Subscription recipient.updated_at` according to `specs/001-report-dashboards/data-model.md`, including target ownership, exactly-one-recipient, token uniqueness, and configured external-recipient-cap rules.
- [ ] T014 [US2] Add subscription and recipient models, schedule validation, timezone-aware next-occurrence calculation, stable opaque-token creation/lookup, and encrypted token persistence in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription_recipient.rb`, and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_schedule.rb`; follow `specs/001-report-dashboards/data-model.md` for `Subscription.dashboard_id`, `Subscription.target_type`, `Subscription.target_id`, `Subscription.created_by_id`, `Subscription.created_at`, `Subscription.updated_at`, `Subscription recipient.subscription_id`, `Subscription recipient.user_id`, `Subscription recipient.email`, `Subscription recipient.frequency`, `Subscription recipient.delivery_time`, `Subscription recipient.time_zone`, `Subscription recipient.format`, `Subscription recipient.skip_empty`, `Subscription recipient.paused_at`, `Subscription recipient.schedule_anchor_date`, `Subscription recipient.next_delivery_at`, `Subscription recipient.manage_token_digest`, `Subscription recipient.manage_token_ciphertext`, `Subscription recipient.last_delivered_at`, `Subscription recipient.created_at`, and `Subscription recipient.updated_at`.
- [ ] T015 [US2] Add authenticated self-subscription and manager team-subscription endpoints and serializers in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb`, `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_subscription_serializer.rb`, and `plugins/discourse-data-explorer/config/routes.rb`; enforce current group/report access and the configured external-recipient cap.
- [ ] T016 [US2] Add unauthenticated recipient-management endpoints in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscription_management_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb` for pause/resume, delivery time, time zone, format, unsubscribe, and adding an external address; expose no target-changing operation and return generic not-found for invalid tokens.
- [ ] T017 [US2] Implement due-recipient delivery and rescheduling in `plugins/discourse-data-explorer/app/jobs/scheduled/deliver_data_explorer_dashboard_subscription.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/deliver_dashboard_subscription.rb`; recheck account membership, query grants, and manager authority for manager-created external deliveries immediately before sending, and suppress unauthorized or configured empty results.
- [ ] T018 [US2] Render snapshot-based table and CSV payloads, account private messages, and external-recipient emails with the stable management URL in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_content.rb` and `plugins/discourse-data-explorer/app/mailers/discourse_data_explorer/dashboard_subscription_mailer.rb`; render charts as tables and attach CSV when selected.
- [ ] T019 [P] [US2] Add member subscribe controls and manager recipient/schedule editor for tile and dashboard targets in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-subscription-controls.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-subscription-editor.gjs`.
- [ ] T020 [US2] Add translated subscription preferences, delivery, recipient-management, and authorization-state messages in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.

**Checkpoint**: Account and email-only recipients receive the latest authorized snapshots on their configured schedules and can manage their own deliveries.

---

## Phase 5: User Story 3 - Share a tile outside the group (Priority: P2)

**Goal**: Managers create revocable, optionally expiring links to a tile's latest authorized snapshot and CSV.

**Independent Test**: Create share links with each supported expiry, view and download as a signed-out visitor, then verify expired, revoked, or unauthorized links return no report content.

### Implementation for User Story 3

- [ ] T021 [US3] Create the tile-share table and indexes in `plugins/discourse-data-explorer/db/migrate/YYYYMMDDHHMMSS_create_data_explorer_dashboard_tile_shares.rb`; implement `Tile share link.tile_id`, `Tile share link.token_digest`, `Tile share link.expires_at`, `Tile share link.revoked_at`, `Tile share link.created_by_id`, `Tile share link.created_at`, and `Tile share link.updated_at` according to `specs/001-report-dashboards/data-model.md`, including unique digest and supported expiry rules.
- [ ] T022 [P] [US3] Add share-link lifecycle and capability validation in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_share.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/create_dashboard_tile_share.rb`; return the raw token only at creation and recheck expiry, revocation, creator authority, tile existence, and current report grant on every use, following `specs/001-report-dashboards/data-model.md` for `Tile share link.tile_id`, `Tile share link.token_digest`, `Tile share link.expires_at`, `Tile share link.revoked_at`, `Tile share link.created_by_id`, `Tile share link.created_at`, and `Tile share link.updated_at`.
- [ ] T023 [US3] Add authenticated create/revoke and anonymous snapshot/CSV routes with safe not-found behavior in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_shares_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`; expose only title, snapshot, refresh time, and CSV, and return no result bytes for inactive capabilities.
- [ ] T024 [P] [US3] Add manager share-link expiry selection, copy-link, and revoke controls in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-share-controls.gjs`.
- [ ] T025 [US3] Add translated public-share, expiry, revocation, and unavailable-link messages in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.

**Checkpoint**: A share URL continues to identify its tile across layout or source edits and stops serving content after expiry, revocation, or loss of authorization.

---

## Phase 6: User Story 4 - Embed a tile in an approved intranet (Priority: P2)

**Goal**: Managers enable a tile-specific embed for administrator-approved hosts, with light/dark rendering and a forum return link.

**Independent Test**: Enable an embed and load it from an approved host in both schemes; verify unapproved origins and disabled/revoked embeds receive no tile result.

### Implementation for User Story 4

- [ ] T026 [US4] Create tile embed-grant persistence and indexes in `plugins/discourse-data-explorer/db/migrate/YYYYMMDDHHMMSS_create_data_explorer_dashboard_tile_embeds.rb`; implement `Tile embed grant.tile_id`, `Tile embed grant.token_digest`, `Tile embed grant.revoked_at`, `Tile embed grant.created_by_id`, `Tile embed grant.created_at`, and `Tile embed grant.updated_at` according to `specs/001-report-dashboards/data-model.md`, including unique digest and revocation semantics.
- [ ] T027 [P] [US4] Implement embed enable/disable and host-origin validation in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_embed.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_access.rb`; normalize and fail closed against `data_explorer_dashboard_embed_hosts`, tile permission, current report grants, and creator management authority, following `specs/001-report-dashboards/data-model.md` for `Tile embed grant.tile_id`, `Tile embed grant.token_digest`, `Tile embed grant.revoked_at`, `Tile embed grant.created_by_id`, `Tile embed grant.created_at`, and `Tile embed grant.updated_at`.
- [ ] T028 [US4] Add authenticated embed configuration and anonymous tile-snapshot endpoints with restrictive frame policy and light/dark scheme handling in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`; include an Open in Discourse link for signed-in viewers.
- [ ] T029 [P] [US4] Add manager embed toggle and copy-snippet controls in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-embed-controls.gjs`.
- [ ] T030 [US4] Add translated embed settings, scheme, host rejection, and disabled-state messages in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.

**Checkpoint**: Embeds serve snapshots only when both the tile grant and approved referring host are valid.

---

## Phase 7: User Story 5 - Move a dashboard between sites (Priority: P2)

**Goal**: Managers export dashboard definitions and preview/confirm an all-or-nothing import that reuses matching reports and limits imported reports to the destination group.

**Independent Test**: Export a dashboard, preview import on a destination with matching and missing reports, confirm replacement, and verify settings/order/report associations; submit an invalid file and verify no data changes.

### Implementation for User Story 5

- [ ] T031 [US5] Implement versioned dashboard JSON serialization and download in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/export_dashboard.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_exports_controller.rb`; include ordered tile settings, parameters, and report definitions while excluding results, credentials, memberships, assignments, recipients, and subscriptions according to `specs/001-report-dashboards/data-model.md`'s `Dashboard export document.format`, `Dashboard export document.version`, `Dashboard export document.group_dashboard`, `Dashboard export document.tiles`, and each exported tile's title, visualization, size, saved parameters, and report definition fields.
- [ ] T032 [P] [US5] Implement bounded-file parsing, version/reference/definition/parameter validation, exact normalized report matching, and a write-free per-tile preview in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/preview_dashboard_import.rb`; validate `Dashboard export document.format`, `Dashboard export document.version`, `Dashboard export document.group_dashboard`, and `Dashboard export document.tiles` per `specs/001-report-dashboards/data-model.md`.
- [ ] T033 [US5] Implement confirmed import revalidation and one-transaction dashboard replacement in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/apply_dashboard_import.rb`; create missing reports only for the destination group and keep them non-editable by report managers.
- [ ] T034 [US5] Add manager/admin export, import-preview, and explicit-confirmation endpoints in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_imports_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`; report per-tile validation failures without applying partial changes.
- [ ] T035 [P] [US5] Add export download, import file selection, affected-tile preview, validation errors, cancel, and explicit replace confirmation UI in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-import-export.gjs`.
- [ ] T036 [US5] Add translated import/export preview, confirmation, validation, and completion messages in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`.

**Checkpoint**: Valid imports reproduce dashboard contents atomically, while any invalid tile leaves destination records unchanged.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close cross-story access, cleanup, and performance gaps from the specification.

- [ ] T037 [P] Add indexes and query-level safeguards needed for ordered dashboard reads and due-recipient scheduling in `plugins/discourse-data-explorer/db/migrate/YYYYMMDDHHMMSS_add_data_explorer_dashboard_lookup_indexes.rb`; preserve unique per-dashboard tile positions and efficient due-recipient lookup.
- [ ] T038 Verify and implement immediate capability invalidation and dependent-record cleanup when group membership, manager authority, or query grants change in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/revoke_dashboard_capabilities.rb`; ensure feature-off mode leaves existing query access and recurring automations unchanged.
- [ ] T039 [P] Update the Data Explorer developer documentation with dashboard settings, authorization boundaries, snapshot behavior, and import/export format in `plugins/discourse-data-explorer/README.md`.
- [ ] T040 Review all dashboard strings, UI-kit usage, authorization checks, and feature-off behavior across `plugins/discourse-data-explorer/config/locales/client.en.yml`, `plugins/discourse-data-explorer/config/locales/server.en.yml`, `plugins/discourse-data-explorer/config/routes.rb`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; defines the feature gate, tile cap, recipient cap, and embed host allowlist.
- **Foundational (Phase 2)**: Depends on setup; creates shared dashboard/tile/manager records and authorization checks. Blocks all user stories.
- **User Stories (Phases 3–7)**: Depend on Phase 2. US2–US5 also depend on US1's tile lifecycle and snapshot behavior. After US1, US2, US3, US4, and US5 can proceed independently of one another, subject to team capacity.
- **Polish (Phase 8)**: Depends on the story work being retained in the release; access invalidation spans all stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; delivers the MVP dashboard and snapshots.
- **US2 (P1)**: Starts after US1 because subscriptions target dashboards/tiles and consume stored snapshots.
- **US3 (P2)**: Starts after US1 because share links identify a stable tile and expose its snapshot.
- **US4 (P2)**: Starts after US1 because embeds expose a tile snapshot and need the tile record.
- **US5 (P2)**: Starts after US1 because import replaces an existing group's dashboard and reuses dashboard tile behavior.

### Parallel Opportunities

- T001 is independent setup work.
- In Phase 2, T002 must precede T003; T004 can be developed in parallel with the model work once the shared interfaces are agreed.
- Within US1, T005 and T006 can proceed in parallel; frontend route/view work (T009–T010) can proceed alongside backend work after the endpoint payload is established. Manager controls (T011) can proceed alongside tile view work.
- After US1, the subscription, share, embed, and import stories can be assigned to separate implementers. Within each story, independent model/service and frontend tasks marked `[P]` can run concurrently after their prerequisites exist.
- Cross-cutting documentation (T039) can run in parallel with feature implementation; T037–T038 follow the relevant schema and access behavior.

## Parallel Example: User Story 1

```text
Task T005: Implement group-scoped dashboard and tile management service in plugins/discourse-data-explorer/app/services/discourse_data_explorer/manage_dashboard.rb
Task T006: Implement snapshot refresh service in plugins/discourse-data-explorer/app/services/discourse_data_explorer/refresh_dashboard_tile.rb
Task T009: Add the dashboard group route and default view in plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports/dashboard.js
Task T010: Build the dashboard tile grid and editor in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile.gjs
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1, including cached snapshots, group authorization, manager controls, and the dashboard/List navigation.
3. Validate US1 against its independent criterion and the relevant `quickstart.md` scenarios before expanding scope.
4. Deliver US1 as the first usable increment; leave scheduled delivery and public capabilities for later story increments.

### Incremental Delivery

1. Add US2 subscriptions after dashboards and snapshots are stable.
2. Add US3 share links and US4 embeds as separate public-access increments, each rechecking current authorization.
3. Add US5 import/export after dashboard creation and tile validation are stable.
4. Finish with cross-story access invalidation and query-performance review.

## Notes

- Every task includes a repository path; `YYYYMMDDHHMMSS` in migration paths is the timestamp Rails assigns when creating the migration.
- `[P]` marks work that can proceed concurrently without modifying the same file or depending on an unfinished task.
- No test-writing tasks are included; the specification supplies independent acceptance criteria and the quickstart scenarios for later implementation validation.
- Preserve current Data Explorer query grants and recurring automations throughout the feature.

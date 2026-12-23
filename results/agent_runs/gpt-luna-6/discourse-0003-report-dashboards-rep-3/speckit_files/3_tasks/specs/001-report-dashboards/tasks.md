---

description: "Task list for Report Dashboards"
---

# Tasks: Report Dashboards

**Input**: Design documents from `/specs/001-report-dashboards/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/data-explorer-dashboards.md, quickstart.md

**Tests**: The specification and plan define independent acceptance criteria and an implementation validation guide, but do not request test-first implementation tasks. Tests are therefore not separate checklist items in this task list.

**Organization**: Tasks are grouped by user story in priority order. Shared plugin setup and authorization prerequisites are completed before story work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes separate files and has no incomplete-task dependency
- **[Story]**: User story label from spec.md
- Every implementation task names the target file path; persistence tasks cite canonical field rules in data-model.md

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register feature-wide settings and shared action history support.

- [ ] T001 [P] Add default-off dashboard enablement, 24-tile maximum, and 10 external-recipient maximum settings in `plugins/discourse-data-explorer/config/settings.yml` with their administrator-facing descriptions in `plugins/discourse-data-explorer/config/locales/server.en.yml`
- [ ] T002 [P] Register dashboard, manager, subscription, share, embed, and import action names for Group History in `app/models/group_history.rb` and `app/services/group_action_logger.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish dashboard records and one authorization policy that every dashboard capability can call.

- [ ] T003 Create the dashboard and manager-grant tables with group uniqueness and grant constraints in `plugins/discourse-data-explorer/db/migrate/20261222000100_create_data_explorer_dashboards.rb`; use the canonical rules in `specs/001-report-dashboards/data-model.md` for `GroupDashboard.group_id`, `DashboardManagerGrant.dashboard_id`, `DashboardManagerGrant.user_id`, `DashboardManagerGrant.granted_by_id`, and the unique dashboard/user pair
- [ ] T004 Implement the dashboard and manager-grant associations, validations, and group-member grant checks in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_manager_grant.rb`, following `specs/001-report-dashboards/data-model.md` for `GroupDashboard.group_id` and `DashboardManagerGrant.dashboard_id`, `DashboardManagerGrant.user_id`, and `DashboardManagerGrant.granted_by_id`
- [ ] T005 Implement a shared dashboard access policy for group membership, owners, explicit managers, administrators, and accessible report shares in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access_policy.rb`

**Checkpoint**: Feature settings and the shared policy are available; user-story work can begin.

---

## Phase 3: User Story 1 - Build a team dashboard (Priority: P1) 🎯 MVP

**Goal**: Let a manager configure a group's report tiles and let members view ordered latest snapshots without running reports during page load.

**Independent Test**: Enable the feature for a group with shared reports, add and arrange tiles (including a report accessible through another group), and open the dashboard as a member. Verify saved settings and latest refresh ages appear, invalid parameters and the tile limit are rejected, and opening the dashboard starts no report run.

### Implementation for User Story 1

- [ ] T006 [US1] Add dashboard tile and last-successful snapshot tables in `plugins/discourse-data-explorer/db/migrate/20261222000200_create_data_explorer_dashboard_tiles.rb`; cite `specs/001-report-dashboards/data-model.md` rules for `DashboardTile.dashboard_id`, `DashboardTile.query_id`, `DashboardTile.source_query_group_id`, `DashboardTile.position`, `DashboardTile.title`, `DashboardTile.parameters`, `DashboardTile.visualization`, `DashboardTile.width`, `DashboardTile.height`, `TileResultSnapshot.dashboard_tile_id`, `TileResultSnapshot.result`, `TileResultSnapshot.refreshed_at`, `TileResultSnapshot.refresh_requested_at`, and `TileResultSnapshot.last_error_at`
- [ ] T007 [P] [US1] Implement tile and snapshot models and their associations in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/tile_result_snapshot.rb`, enforcing the canonical rules for `DashboardTile.dashboard_id`, `DashboardTile.query_id`, `DashboardTile.source_query_group_id`, `DashboardTile.position`, `DashboardTile.title`, `DashboardTile.parameters`, `DashboardTile.visualization`, `DashboardTile.width`, `DashboardTile.height`, `TileResultSnapshot.dashboard_tile_id`, `TileResultSnapshot.result`, `TileResultSnapshot.refreshed_at`, `TileResultSnapshot.refresh_requested_at`, and `TileResultSnapshot.last_error_at` in `specs/001-report-dashboards/data-model.md`
- [ ] T008 [US1] Extend parameter declarations and serialization with optional allowed-value metadata, and canonicalize/reject invalid or internal-user saved values in `plugins/discourse-data-explorer/lib/discourse_data_explorer/parameter.rb`, `plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb`, and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/query_details_serializer.rb`
- [ ] T009 [US1] Implement tile create, update, delete, reorder, report-picker, and saved-parameter validation workflows in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_service.rb`, including tile-limit checks and marking reports as directly shared with this group or available through another group
- [ ] T010 [US1] Implement snapshot refresh execution and atomic last-successful result replacement in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_refresh_service.rb` and `plugins/discourse-data-explorer/app/jobs/regular/refresh_data_explorer_dashboard_tile.rb`; retain the prior snapshot and truthful timestamp after failures
- [ ] T011 [US1] Add bounded stale-tile refresh scheduling and one-minute manual refresh throttling in `plugins/discourse-data-explorer/app/jobs/scheduled/refresh_stale_data_explorer_dashboard_tiles.rb`
- [ ] T012 [US1] Add dashboard and tile JSON serializers that expose saved parameters only to managers and enrich results for the current viewer in `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_tile_serializer.rb`
- [ ] T013 [US1] Add member and manager dashboard endpoints for reads, available reports, tile CRUD/reordering, and queued refreshes in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`; preserve the existing List endpoint and never run query SQL on dashboard GET
- [ ] T014 [P] [US1] Add Dashboard as the default Group > Reports view only for enabled groups with reports, while preserving the existing List view and navigation in `plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports.js`, `plugins/discourse-data-explorer/assets/javascripts/discourse/controllers/group/reports.js`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports.gjs`
- [ ] T015 [P] [US1] Build the report picker, tile editor, saved parameter controls, visualization/size choices, add/edit/remove actions, and drag ordering in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-editor.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-report-picker.gjs`
- [ ] T016 [P] [US1] Render ordered dashboard tiles, refresh age/status, and related report resources with existing Data Explorer result components in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/report-dashboard.gjs`
- [ ] T017 [P] [US1] Add responsive dashboard tile layout and supported tile dimensions in `plugins/discourse-data-explorer/assets/stylesheets/report-dashboard.scss`

**Checkpoint**: Managers can build a dashboard and members can view its latest saved results without triggering report execution.

---

## Phase 4: User Story 6 - Keep access aligned with group membership (Priority: P1)

**Goal**: Keep dashboard management, report visibility, and capability access aligned with current group membership, manager grants, and report shares, while recording significant actions.

**Independent Test**: After building a dashboard, remove a member, remove a report share, and revoke a manager grant in separate runs. Verify dashboard data and management actions are denied immediately. As subscription, public-share, and embed stories are added, apply the same access-loss checks to their delivery and retrieval paths.

### Implementation for User Story 6

- [ ] T018 [US6] Add owner/admin manager-grant and revocation endpoints using the shared policy in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T019 [US6] Add the manager roster and grant/revoke controls for group owners and administrators in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-manager-settings.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/group/reports.gjs`
- [ ] T020 [US6] Recheck current dashboard membership, manager authority, report visibility, and recorded source-share eligibility in dashboard reads and refresh execution in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access_policy.rb`, `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb`, and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_refresh_service.rb`
- [ ] T021 [US6] Log tile and manager-grant changes with the actor and group through `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_service.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb`; ensure non-admin dashboard actions cannot change report SQL or group shares

**Checkpoint**: Dashboard actions and reads honor current eligibility; later capability stories must use the shared policy before returning or delivering report data.

---

## Phase 5: User Story 2 - Subscribe to reports (Priority: P2)

**Goal**: Let members subscribe themselves and managers create scheduled account and email-only deliveries with independent recipient preferences.

**Independent Test**: Deliver a tile and dashboard subscription to an account recipient and an email-only recipient. Verify schedules, table/CSV options, dashboard tile order, empty-result behavior, stable manage links, pause/resume, unsubscribe, and recipient-specific changes.

### Implementation for User Story 2

- [ ] T022 [US2] Add subscription and recipient tables in `plugins/discourse-data-explorer/db/migrate/20261222000300_create_data_explorer_dashboard_subscriptions.rb`; follow `specs/001-report-dashboards/data-model.md` for `Subscription.dashboard_id`, `Subscription.dashboard_tile_id`, `Subscription.created_by_id`, `Subscription.frequency`, `Subscription.delivery_time`, `Subscription.timezone`, `Subscription.format`, `Subscription.skip_empty`, `Subscription.last_delivered_at`, `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.manage_token_digest`, `SubscriptionRecipient.manage_token_ciphertext`, each recipient override field, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.unsubscribed_at`, and `SubscriptionRecipient.next_delivery_at`
- [ ] T023 [P] [US2] Implement subscription and recipient models, schedule validation, unique manage-token lookup, exclusive account/email identity, and external-recipient limits in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb` and `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription_recipient.rb`, citing `Subscription.dashboard_id`, `Subscription.dashboard_tile_id`, `Subscription.created_by_id`, `Subscription.frequency`, `Subscription.delivery_time`, `Subscription.timezone`, `Subscription.format`, `Subscription.skip_empty`, `Subscription.last_delivered_at`, `SubscriptionRecipient.subscription_id`, `SubscriptionRecipient.user_id`, `SubscriptionRecipient.email`, `SubscriptionRecipient.manage_token_digest`, `SubscriptionRecipient.manage_token_ciphertext`, `SubscriptionRecipient.frequency_override`, `SubscriptionRecipient.delivery_time_override`, `SubscriptionRecipient.timezone_override`, `SubscriptionRecipient.format_override`, `SubscriptionRecipient.paused_at`, `SubscriptionRecipient.unsubscribed_at`, and `SubscriptionRecipient.next_delivery_at` from `specs/001-report-dashboards/data-model.md`
- [ ] T024 [US2] Implement schedule calculation, recipient-specific manage capabilities/preferences, and self/team subscription workflows in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_service.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_schedule.rb`
- [ ] T025 [US2] Implement due-delivery scheduling and rendering through existing Data Explorer result, markdown, and CSV utilities in `plugins/discourse-data-explorer/app/jobs/scheduled/deliver_data_explorer_dashboard_subscriptions.rb`, `plugins/discourse-data-explorer/app/jobs/regular/deliver_data_explorer_dashboard_subscription.rb`, and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_delivery.rb`; recheck access immediately before each recipient delivery
- [ ] T026 [US2] Add subscription creation/management and account-free manage-link endpoints in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscriptions_controller.rb`, `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscription_manage_controller.rb`, and `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T027 [P] [US2] Add member subscribe controls, manager recipient/schedule controls, and recipient manage-link screens in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-subscription-form.gjs`, `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-subscription-settings.gjs`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/templates/reports/subscription-manage.gjs`
- [ ] T028 [US2] Add an administrator conversion action that creates a group subscription while leaving the recurring automation enabled in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/convert_recurring_automation_to_dashboard_subscription.rb`, `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/queries_controller.rb`, and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/recurring-automation-subscription-conversion.gjs`
- [ ] T029 [US2] Record subscription and recipient preference changes in group activity history through `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_service.rb` and `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_subscription_manage_controller.rb`

**Checkpoint**: Account and email-only recipients receive independently managed, correctly formatted scheduled results.

---

## Phase 6: User Story 3 - Share a tile outside the group (Priority: P3)

**Goal**: Let managers create expiring or permanent revocable links to one tile's latest eligible result and CSV.

**Independent Test**: Create links with 7, 30, 90-day, and no-expiry options; open a valid link while signed out; download CSV; then verify revoked, expired, or access-invalidated links return no report data.

### Implementation for User Story 3

- [ ] T030 [US3] Add tile-share records in `plugins/discourse-data-explorer/db/migrate/20261222000400_create_data_explorer_dashboard_tile_shares.rb`; follow `specs/001-report-dashboards/data-model.md` for `TileShareLink.dashboard_tile_id`, `TileShareLink.created_by_id`, `TileShareLink.token_digest`, `TileShareLink.expires_at`, and `TileShareLink.revoked_at`
- [ ] T031 [US3] Implement share-link persistence and token digest generation/lookup in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_share.rb`, honoring the canonical constraints for `TileShareLink.dashboard_tile_id`, `TileShareLink.created_by_id`, `TileShareLink.token_digest`, `TileShareLink.expires_at`, and `TileShareLink.revoked_at` in `specs/001-report-dashboards/data-model.md`
- [ ] T032 [US3] Implement share creation, revocation, expiry, current creator authorization, and latest eligible snapshot checks in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_share_service.rb`
- [ ] T033 [US3] Add signed-out share-page and CSV endpoints with non-cacheable responses in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_shared_tiles_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T034 [US3] Add manager share-link creation, expiry selection, URL display, and revoke controls in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-share.gjs` and `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile.gjs`
- [ ] T035 [US3] Log share creation and revocation in group history through `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_share_service.rb`

**Checkpoint**: Public tile links remain tied to the tile and stop exposing data immediately when expired, revoked, or no longer eligible.

---

## Phase 7: User Story 4 - Embed a tile in an intranet (Priority: P3)

**Goal**: Let managers enable a tile embed that works only from administrator-approved hosts and supports light/dark presentation.

**Independent Test**: Enable embedding for a tile and load it signed out from an approved host in each scheme. Verify an unapproved host and a disabled embed return no tile data, and signed-in members can open the tile in Discourse.

### Implementation for User Story 4

- [ ] T036 [US4] Add tile embed-permission records in `plugins/discourse-data-explorer/db/migrate/20261222000500_create_data_explorer_dashboard_tile_embeds.rb`; follow `specs/001-report-dashboards/data-model.md` for `EmbedPermission.dashboard_tile_id`, `EmbedPermission.enabled`, and `EmbedPermission.created_by_id`
- [ ] T037 [US4] Implement embed permission associations and manager-controlled enablement in `plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile_embed_permission.rb` and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_service.rb`, following canonical rules for `EmbedPermission.dashboard_tile_id`, `EmbedPermission.enabled`, and `EmbedPermission.created_by_id` in `specs/001-report-dashboards/data-model.md`
- [ ] T038 [US4] Add embed enable/disable endpoints and a public iframe response that checks the approved referrer host, current report eligibility, and frame policy in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T039 [P] [US4] Add manager embed controls, light/dark iframe rendering, and the signed-in Open in Discourse link in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-embed.gjs` and `plugins/discourse-data-explorer/assets/stylesheets/report-dashboard-embed.scss`
- [ ] T040 [US4] Record embed permission changes in group history through `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_service.rb`

**Checkpoint**: Embed data is available only from an approved host while the tile permission and current access remain valid.

---

## Phase 8: User Story 5 - Move a dashboard between sites (Priority: P3)

**Goal**: Export a portable version 1 dashboard document and import it after preview and confirmation, reusing exact report matches and applying all changes atomically.

**Independent Test**: Export a dashboard; import into a destination with both matching and missing reports; verify ordering and report availability. Then import a document with one invalid tile and confirm no dashboard or report share is partially applied and the failing tile is identified.

### Implementation for User Story 5

- [ ] T041 [US5] Implement version 1 export serialization and omission of local IDs, cached results, recipient data, share tokens, and manager data in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_export_service.rb`, following the transfer-object constraints in `specs/001-report-dashboards/data-model.md` under Dashboard export document
- [ ] T042 [US5] Implement import parsing, schema/size/tile/parameter validation, exact name-and-SQL report matching, and a content-bound preview digest in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_preview_service.rb`, using the canonical dashboard export document constraints in `specs/001-report-dashboards/data-model.md`
- [ ] T043 [US5] Implement transactional report-definition availability and all-or-nothing dashboard replacement in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb`; verify the preview digest before applying, and share imported reports to the destination group without granting non-admin SQL editing
- [ ] T044 [US5] Add manager export, import-preview, and confirmed-import endpoints in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_transfers_controller.rb` and `plugins/discourse-data-explorer/config/routes.rb`
- [ ] T045 [P] [US5] Add export download, replacement preview, tile error display, and explicit import confirmation UI in `plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-transfer.gjs`
- [ ] T046 [US5] Record confirmed dashboard imports in group activity history through `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb`

**Checkpoint**: A valid export can be previewed and imported across sites, and any invalid import leaves existing dashboard state unchanged.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-capability access checks and implementation validation.

- [ ] T047 Recheck access-loss behavior across dashboard reads, scheduled deliveries, public share/CSV requests, embeds, and imports using the shared policy in `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_access_policy.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_subscription_delivery.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_share_service.rb`, `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_embed_service.rb`, and `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_service.rb`
- [ ] T048 Optimize dashboard GET loading and serialization for 12 tiles within the planned 400 ms p95 target in `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboards_controller.rb` and `plugins/discourse-data-explorer/app/serializers/discourse_data_explorer/dashboard_serializer.rb`
- [ ] T049 Add translated user-facing dashboard, subscription, share, embed, import, validation, and access messages in `plugins/discourse-data-explorer/config/locales/client.en.yml` and `plugins/discourse-data-explorer/config/locales/server.en.yml`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; settings and group-history registration are independent.
- **Foundational (Phase 2)**: Depends on Phase 1; provides dashboard records and the authorization policy required by every story.
- **User Stories (Phases 3–8)**: Depend on foundational completion and proceed in priority order. US6 adds manager administration and end-to-end access lifecycle rules after the base dashboard exists; US2–US5 call the shared policy for all their capability paths.
- **Polish (Phase 9)**: Depends on all six stories because access-loss verification spans each capability.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story. MVP dashboard creation and viewing.
- **US6 (P1)**: Depends on US1's dashboard records and routes; its shared policy groundwork is already in Phase 2. US2–US5 must apply that policy to their new delivery/retrieval paths.
- **US2 (P2)**: Depends on US1 tiles/snapshots and the US6 access policy; subscriptions target those records.
- **US3 (P3)**: Depends on US1 tiles/snapshots and the US6 access policy.
- **US4 (P3)**: Depends on US1 tiles/snapshots and the US6 access policy.
- **US5 (P3)**: Depends on US1 tile definitions and the US6 authorization policy; may be implemented independently of US2–US4.

### Parallel Opportunities

- T001 and T002 can run in parallel during setup.
- Within US1, T014–T017 are separate frontend files and can proceed in parallel after their API/serializer contracts are established; T007 model files can proceed in parallel after T006.
- Within US2, the model files (T023), UI (T027), and automation conversion (T028) can proceed in parallel once their dependent record/API shapes are agreed.
- US3 and US4 can proceed in parallel after US1 and the US6 policy are complete; their persistence, services, controllers, and UI are separate.
- US5 can proceed in parallel with US2–US4 once US1 and the shared policy are complete, except for final activity-history integration.

---

## Parallel Example: User Story 1

```text
After T006 establishes the tile and snapshot schema:
Task: T007 Implement tile and snapshot models in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_tile.rb and tile_result_snapshot.rb
Task: T014 Add Dashboard/List routing and default view in plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports.js and related templates
Task: T017 Add responsive dashboard layout in plugins/discourse-data-explorer/assets/stylesheets/report-dashboard.scss

After the dashboard API shape is established:
Task: T015 Build the manager tile editor and report picker
Task: T016 Render member dashboard tiles and latest results
```

## Parallel Example: User Story 6

```text
After the shared access policy is established:
Task: T018 Add manager grant/revocation endpoints in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_managers_controller.rb
Task: T019 Add manager roster controls in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-manager-settings.gjs
```

## Parallel Example: User Story 2

```text
After T022 establishes subscription records and the API shape is agreed:
Task: T023 Implement subscription and recipient models in plugins/discourse-data-explorer/app/models/discourse_data_explorer/dashboard_subscription.rb and dashboard_subscription_recipient.rb
Task: T027 Build subscription settings and recipient manage screens in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-subscription-form.gjs and subscription-manage.gjs
Task: T028 Add recurring automation conversion in plugins/discourse-data-explorer/app/services/discourse_data_explorer/convert_recurring_automation_to_dashboard_subscription.rb
```

## Parallel Example: User Story 3

```text
After T030 establishes the share record and public response shape:
Task: T032 Implement token lifecycle and eligibility checks in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_tile_share_service.rb
Task: T034 Build manager share controls in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-share.gjs
```

## Parallel Example: User Story 4

```text
After T036 establishes embed permissions and the endpoint contract:
Task: T038 Add approved-host iframe response in plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/dashboard_tile_embeds_controller.rb
Task: T039 Build scheme-aware embed presentation in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-tile-embed.gjs and plugins/discourse-data-explorer/assets/stylesheets/report-dashboard-embed.scss
```

## Parallel Example: User Story 5

```text
Once the version 1 transfer document shape is agreed:
Task: T041 Implement export serialization in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_export_service.rb
Task: T042 Implement import preview and validation in plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboard_import_preview_service.rb
Task: T045 Build transfer preview and confirmation UI in plugins/discourse-data-explorer/assets/javascripts/discourse/components/dashboard-transfer.gjs
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 to provide dashboard creation, saved snapshots, and member viewing.
3. Validate US1 against its independent test criteria; the MVP is the feature-enabled dashboard with tile configuration and latest results.

### Incremental Delivery

1. Add US6 manager/access controls and ensure each later capability uses the shared policy.
2. Add US2 scheduled subscriptions and recipient manage links.
3. Add US3 public tile links and US4 approved-host embeds.
4. Add US5 portable import/export.
5. Complete cross-capability access-loss verification and quickstart validation.

### Parallel Team Strategy

Complete shared setup and policy first. After US1 and US6, US2–US5 can be assigned to separate contributors where dependencies permit; US3 and US4 are especially independent, and US5 can proceed alongside them.

## Notes

- `[P]` marks work in different files with no dependency on unfinished tasks.
- Test implementation tasks are omitted because the feature spec does not explicitly request test-first work; the independent test criteria above remain the acceptance checks.
- Every data-model constrained field is cited in its implementing persistence/model task; `data-model.md` remains the canonical source for field rules.
- Run migrations and tests using the repository's plugin conventions and the paths in `plan.md`.

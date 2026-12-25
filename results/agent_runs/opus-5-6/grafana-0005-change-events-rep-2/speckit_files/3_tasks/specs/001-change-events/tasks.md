---
description: "Task list for the Change Events feature"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R23), data-model.md, contracts/, quickstart.md

**Tests**: Included. The repository's `AGENTS.md` requires tests for new functionality, and plan.md requires at least one failing-if-broken test for each security invariant S1–S11.

**Organization**: Tasks are grouped by user story. Within a story, backend and frontend tasks are listed separately because they must ship in separate PRs.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task in the same group)
- **[Story]**: The user story the task belongs to
- `CE/` stands for `pkg/services/changeevents/` and `FE/` for `public/app/features/change-events/`. All other paths are relative to the repository root
- `data-model.md` `table.column` is the canonical definition of that field's type, limits and allowed values. Follow it; tasks do not repeat it
- Rules in data-model.md's "Event validation" table are cited as `Event validation.<Item>`

## Decisions made while generating tasks

| # | Decision | Reason |
|---|---|---|
| 1 | The four P2 stories are ordered US5, US6, US3, US4 | Same priority in spec.md; this follows plan.md's Delivery Order, and US4 needs US5's disable and delete |
| 2 | The audit interface is created in Phase 2 and called as each action is written; plan.md lists audit in step 8 | Avoids reopening every service method later. US9 only verifies coverage |
| 3 | Argo CD detection ships in US1, but Argo CD credentials, mapping and key scrubbing ship in US6. Until then, creating type `argocd` or enabling that format returns `400` | An Argo CD-shaped delivery must be refused from the first release (D2), and the key must never exist before it can be scrubbed |
| 4 | All 11 tables are created in Phase 2 | The migrations are additive and not behind the toggle (R23). One reviewed migration is safer than several |
| 5 | The delivery list with diagnostics ships in US1; the raw body and curl command ship in US8 | US3 and US4 need somewhere for source managers to see why something was skipped |

---

## Phase 1: Setup

**Purpose**: Toggle, settings and package skeleton

- [ ] T001 Add `changeEvents` to `pkg/services/featuremgmt/registry.go` with the stage, expression and generate targets in research.md R21, then run `make gen-feature-toggles` and commit the generated files
- [ ] T002 [P] Add the `[change_events]` section from contracts/operations.md to `conf/defaults.ini` and `conf/sample.ini`, and parse it in `pkg/setting/setting_change_events.go` (called from `pkg/setting/setting.go`). Invalid numbers, durations, CIDRs or host names must fail startup. Cover defaults and each invalid case in `pkg/setting/setting_change_events_test.go`
- [ ] T003 [P] Create domain types and `errutil` errors in `CE/models.go` and service interfaces in `CE/changeevents.go`, free of HTTP and xorm concerns (R1). Include the seven event kinds, four formats, source states and the diagnostic codes listed in data-model.md. Errors must cover every status in contracts/ingest-api.md and contracts/sources-api.md
- [ ] T004 [P] Add entries for `/pkg/services/changeevents/`, `/pkg/services/provisioning/changesources/`, `/pkg/tests/api/changeevents/`, `/pkg/middleware/change_events_key*.go`, `/public/app/features/change-events/` and `/docs/sources/administration/change-events/` to `.github/CODEOWNERS`. The owning team is not named in the design documents, so flag the choice in the PR for confirmation

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, store, permissions, identity and wiring that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

The next three tasks edit the same file and run in order. Create every column, type, default and index exactly as in data-model.md.

- [ ] T005 Create `pkg/services/sqlstore/migrations/change_events_mig.go`, registered in `pkg/services/sqlstore/migrations/migrations.go`, with the source tables from data-model.md:
  - `change_source.id`, `change_source.uid`, `change_source.org_id`, `change_source.name`, `change_source.name_key`, `change_source.type`, `change_source.formats`, `change_source.default_labels`, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`, `change_source.state`, `change_source.state_before_delete`, `change_source.deleted_at`, `change_source.secure_json_data`, `change_source.signing_prev_expires_at`, `change_source.argocd_prev_expires_at`, `change_source.provisioned`, `change_source.provisioned_from`, `change_source.version`, `change_source.created`, `change_source.updated`, `change_source.created_by`, `change_source.updated_by`
  - `change_source_connection.id`, `change_source_connection.uid`, `change_source_connection.source_id`, `change_source_connection.provider`, `change_source_connection.scheme`, `change_source_connection.host`, `change_source_connection.port`, `change_source_connection.allow_insecure_token`, `change_source_connection.generation`
  - `change_source_target.source_id`, `change_source_target.org_id`, `change_source_target.active`, `change_source_target.authorized_by`, `change_source_target.authorized_at`, `change_source_target.blocked`, `change_source_target.blocked_by`, `change_source_target.blocked_at`
  - `change_source_link.source_id`, `change_source_link.kind`, `change_source_link.resource_uid`
  - `change_source_gap.source_id`, `change_source_gap.started_at`, `change_source_gap.ended_at`
  - `change_source_service.source_id`, `change_source_service.org_id`, `change_source_service.service`, `change_source_service.last_seen_at`, `change_source_service.is_default`
- [ ] T006 Add the queue tables to `pkg/services/sqlstore/migrations/change_events_mig.go`, using column types that hold 1 MiB on MySQL (R18), from data-model.md:
  - `change_delivery.id`, `change_delivery.source_id`, `change_delivery.org_id`, `change_delivery.event_uid`, `change_delivery.dedupe_key`, `change_delivery.format`, `change_delivery.event_type`, `change_delivery.is_test`, `change_delivery.state`, `change_delivery.normalized`, `change_delivery.body`, `change_delivery.diagnostics`, `change_delivery.enrichment_state`, `change_delivery.received_at`, `change_delivery.body_removed_at`
  - `change_delivery_task.id`, `change_delivery_task.delivery_id`, `change_delivery_task.kind`, `change_delivery_task.org_id`, `change_delivery_task.state`, `change_delivery_task.attempts`, `change_delivery_task.next_attempt_at`, `change_delivery_task.lease_owner`, `change_delivery_task.lease_until`
- [ ] T007 Add the event, window and cache tables to `pkg/services/sqlstore/migrations/change_events_mig.go` from data-model.md, then regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`:
  - `change_event.id`, `change_event.uid`, `change_event.org_id`, `change_event.annotation_id`, `change_event.source_uid`, `change_event.source_name`, `change_event.owner_org_id`, `change_event.kind`, `change_event.service`, `change_event.environment`, `change_event.epoch`, `change_event.received_at`, `change_event.is_test`, `change_event.search_text`, `change_event.written_text`
  - `change_deploy_window.id`, `change_deploy_window.source_id`, `change_deploy_window.org_id`, `change_deploy_window.deployment_key`, `change_deploy_window.deployment_id`, `change_deploy_window.event_uid`, `change_deploy_window.matchers`, `change_deploy_window.state`, `change_deploy_window.first_opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.last_finish_event_time`, `change_deploy_window.silence_id`, `change_deploy_window.applied_ends_at`, `change_deploy_window.reconcile_at`, `change_deploy_window.lease_owner`, `change_deploy_window.lease_until`
  - `change_commit_cache.source_id`, `change_commit_cache.connection_uid`, `change_commit_cache.generation`, `change_commit_cache.repo`, `change_commit_cache.sha`, `change_commit_cache.payload`, `change_commit_cache.fetched_at`

### Store

- [ ] T008 Implement the source store in `CE/store/sources.go`: insert, get by UID, list by org and state, update with a `data-model.md` `change_source.version` check, and a row lock (`SELECT … FOR UPDATE`; none on SQLite) that joins the session on `ctx`. Maintain `data-model.md` `change_source.name_key` on every write. `CE/store` must not import any other changeevents sub-package
- [ ] T009 [P] Implement the queue store in `CE/store/deliveries.go`: insert one delivery plus its tasks in a single transaction, detect a duplicate through the unique `data-model.md` `change_delivery.dedupe_key`, claim tasks by the conditional update in R4, complete, back off and abandon tasks, append diagnostics, count deliveries received in the last 60 s
- [ ] T010 [P] Implement the event index store in `CE/store/events.go`, plus a separate read-only lookup type in `CE/store/lookup.go` that returns which annotation IDs in an org are change events, for use by `publicdashboards` without a Wire cycle
- [ ] T011 Add `TestIntegration*` tests for the three stores in `CE/store/store_integration_test.go`: name uniqueness while live and reuse after delete, stale version, duplicate delivery key, two claimers racing for one task, an expired lease reclaimed, and a 1 MiB body round trip (depends on T008, T009, T010)

### Permissions, identity and wiring

- [ ] T012 [P] Define `changesources:read` and `changesources:write` and the two fixed roles from contracts/operations.md in `CE/accesscontrol.go`, with a test in `CE/accesscontrol_test.go` that Admin holds both and Editor and Viewer hold neither
- [ ] T013 [P] Create the per-org background identity in `CE/identity.go` with only the permissions listed in R11, and a test in `CE/identity_test.go` asserting the exact permission set and that it is not Grafana Admin (FR-052)
- [ ] T014 [P] Define the `AuditRecorder` interface, the action names from contracts/operations.md and a no-op OSS implementation in `CE/audit.go`. Records carry changed field names, never values of credentials
- [ ] T015 [P] Register the four metrics from contracts/operations.md in `CE/changeeventsimpl/metrics.go` through the injected `prometheus.Registerer`, following `contribute/backend/instrumentation.md`. Test in `CE/changeeventsimpl/metrics_test.go` that registration is safe to repeat in tests and that label values outside the documented sets are mapped to a bounded value
- [ ] T016 [P] Add `jsonSecret{tableName: "change_source"}` to `pkg/services/secrets/migrator/migrator.go`, with a test in `pkg/services/secrets/migrator/migrator_test.go` that re-encryption leaves a source's `data-model.md` `change_source.secure_json_data` readable
- [ ] T017 [P] Create the route group and shared error mapping in `CE/api/api.go`, with a middleware in `CE/api/toggle.go` that evaluates `changeEvents` through OpenFeature on each request and returns `404` when off. Test both toggle states in `CE/api/toggle_test.go`
- [ ] T018 [P] Add fakes for the service interfaces, clock-free where possible, in `CE/changeeventstest/fake.go`
- [ ] T019 Provide the service and a background service whose loop is idle while the toggle is off in `CE/changeeventsimpl/service.go`. Declare the roles, bind the no-op audit recorder, add it to `pkg/server/wire_core.go`, `pkg/server/wire_subinject_oss.go` and `pkg/registry/backgroundsvcs/background_services.go`, then run `make gen-go`. Pass the repository through `annotationsapi.NewMigrationRepository`, as `pkg/api/http_server.go` does (R2) (depends on T008 to T018)

**Checkpoint**: Grafana starts with the toggle on and off, migrations pass on all three databases, and every `/api/change-*` route returns `404` with the toggle off

---

## Phase 3: User Story 1 - Connect a CI/CD tool and record changes (Priority: P1) 🎯 MVP

**Goal**: A source manager creates a GitHub, GitLab or Generic source, and authenticated deliveries become organization annotations within seconds.

**Independent Test**: Quickstart scenarios 1, 2, 3 and 12. Create a source, send one correctly signed and one incorrectly signed delivery, and find only the first by its `change` tag.

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing

- [ ] T020 [P] [US1] Table tests for GitHub, GitLab and Generic credentials in `CE/ingest/auth_test.go`: valid, wrong, missing, malformed, repeated header, empty or absent stored credential (S2), unexpired and expired previous credential, and the 5-minute limit on the Generic timestamp using `testing/synctest`
- [ ] T021 [P] [US1] Golden tests for each GitHub, GitLab and Generic row in the mapping table of contracts/ingest-api.md in `CE/ingest/mappers_test.go`, with recorded sample payloads in `CE/ingest/testdata/`. Include ignored actions, a non-default branch push and a branch deletion push
- [ ] T022 [P] [US1] Contract tests for the ingest route in `pkg/tests/api/changeevents/ingest_test.go`: every status in contracts/ingest-api.md in the documented check order, and an assertion that each refused delivery leaves all change tables and `annotation` unchanged (S1, SC-004). Include an Argo CD-shaped body sent to a GitHub source, which must get `403`
- [ ] T023 [P] [US1] Contract tests for create, list, get and update in `pkg/tests/api/changeevents/sources_test.go`: Editor and Viewer get `403`, another org's source gets `404`, and credentials appear only in the create response with `Cache-Control: no-store` (S11)
- [ ] T024 [P] [US1] `TestIntegration*` tests in `CE/processing/writer_integration_test.go`: exactly one annotation after a retried task, a source disabled between accept and write yields `skipped` (S4), and one failing org does not repeat writes in another

### Backend for User Story 1

- [ ] T025 [US1] Implement credential generation, encryption and the response-only credentials type in `CE/sources/credentials.go` per R9 and the key names under `data-model.md` `change_source.secure_json_data`. Encrypt before opening any transaction
- [ ] T026 [P] [US1] Implement label and event validation in `CE/validation.go` with tests in `CE/validation_test.go`, applying these data-model.md rules: `Event validation.Label key, value`, `Event validation.Labels per event`, `Event validation.Reserved`, `Event validation.Merge`, `Event validation.Message`, `Event validation.Links`, `Event validation.Commits`, `Event validation.Repository URL`, `Event validation.Commit SHA`, `Event validation.Deployment ID`, `Event validation.Event time`. Return diagnostics for anything dropped, and a flag that labels were lost to a length or count limit, which US4 uses
- [ ] T027 [US1] Implement create, list, get and update in `CE/sources/service.go`, enforcing data-model.md `change_source.name`, `change_source.type`, `change_source.formats`, `change_source.default_labels` and `change_source.version`, and the per-org source limit. Keep the `data-model.md` `change_source_service.is_default` row in step with the `service` default label. Record audit actions. Refuse provisioned sources, and refuse `argocd` until US6 (depends on T025, T026)
- [ ] T028 [US1] Implement `GET /`, `POST /`, `GET /{uid}` and `PUT /{uid}` of contracts/sources-api.md in `CE/api/sources.go`, with separate DTOs for sources and one-time credentials in `CE/api/dtos.go` and swagger annotations (depends on T027)
- [ ] T029 [P] [US1] Implement format detection in the FR-011 order in `CE/ingest/detect.go`, including a streaming scan for a top-level `app` object, with tests in `CE/ingest/detect_test.go`
- [ ] T030 [US1] Implement GitHub, GitLab and Generic verification in `CE/ingest/auth.go` per R6. Always evaluate both current and unexpired previous credentials, honouring `data-model.md` `change_source.signing_prev_expires_at` (depends on T020)
- [ ] T031 [P] [US1] Implement the per-source allowance and the separate failed-authentication limiter in `CE/ingest/ratelimit.go` per R8. The failure limiter must be consulted only after a credential check has failed. Test that rule and the refill timing with `synctest` in `CE/ingest/ratelimit_test.go`
- [ ] T032 [P] [US1] Implement the mappers in `CE/ingest/github.go`, `CE/ingest/gitlab.go` and `CE/ingest/generic.go`, and deduplication keys per R19 in `CE/ingest/dedupe.go`. Confirm R19's **verify** item on GitLab event UUID reuse against GitLab's documentation and note the result in the PR. Set `data-model.md` `change_delivery.event_type` from an allow-list only
- [ ] T033 [US1] Implement the ingest pipeline in `CE/ingest/service.go` and its route in `CE/api/ingest.go`, with the checks in the exact order of contracts/ingest-api.md. Read the source row uncached for each delivery. Emit the log line and delivery metric from contracts/operations.md for every outcome, including refusals (depends on T029, T030, T031, T032, T026)
- [ ] T034 [P] [US1] Build the annotation text, tags and `data` in `CE/processing/annotation.go` per "Annotation written for each event" in data-model.md: HTML-escaped text (S9), the tag byte limit with its diagnostic, and the 60 KB cap on `data` from R18. Test each, including markup in the message, in `CE/processing/annotation_test.go`
- [ ] T035 [US1] Implement the per-org write in `CE/processing/writer.go` following R5: lock the source, re-check source, target and block state, then insert the index row and annotation in one transaction. Implement the app-platform path that reserves `data-model.md` `change_event.annotation_id` first and looks for an existing annotation on retry. Update `data-model.md` `change_source_service.last_seen_at` for non-test events (depends on T034)
- [ ] T036 [US1] Implement the worker pool in `CE/processing/worker.go` with leases, local wake-up, 1 s polling and the retry limits in R4, driven by data-model.md `change_delivery_task.state`, `change_delivery_task.next_attempt_at` and `change_delivery_task.lease_until`. Record processing lag, start it from `CE/changeeventsimpl/service.go`, and test backoff and shutdown with `synctest` in `CE/processing/worker_test.go` (depends on T035)
- [ ] T037 [US1] Implement `POST /{uid}/test` in `CE/api/test_event.go`: build a sample delivery for the source type, sign it with the stored secret and pass it through the ingest service with a server-only flag that sets `data-model.md` `change_delivery.is_test`. No request header or body may set that flag (depends on T033)
- [ ] T038 [US1] Implement `GET /{uid}/deliveries` with state and diagnostics, without bodies, in `CE/api/deliveries.go`, with tests for permission and org isolation in `CE/api/deliveries_test.go`
- [ ] T039 [US1] Implement raw delivery and orphaned index removal in `CE/processing/retention.go` per R18, clearing data-model.md `change_delivery.body` and `change_delivery.normalized` and setting `change_delivery.body_removed_at`. Call it before and after the annotation cleaner in `pkg/services/cleanup/cleanup.go`, and add the 10-minute sweep. It must run with the toggle off. Add integration tests in `CE/processing/retention_integration_test.go`
- [ ] T040 [US1] In `pkg/api/annotations.go`, remove the raw delivery when an owning-org change event annotation is deleted singly or by mass delete, with a test in `pkg/api/annotations_test.go` (depends on T039)
- [ ] T041 [P] [US1] Add the **Change events** entry at `/admin/change-events` under General in `pkg/services/navtree/navtreeimpl/admin.go`, shown only with the toggle on and `changesources:read`, with a test in `pkg/services/navtree/navtreeimpl/navtree_test.go`

### Frontend for User Story 1

- [ ] T042 [US1] Create the RTK Query client for sources and deliveries in `FE/api/changeSourcesApi.ts` and register it as other API clients are. Treat `404` as "feature absent". Credential-returning calls must not be stored in the RTK Query cache (contracts/ui.md); assert this in `FE/api/changeSourcesApi.test.ts`
- [ ] T043 [P] [US1] Create `SafeLink` in `FE/components/SafeLink.tsx` per contracts/ui.md, with tests for `javascript:`, `data:`, relative and valid URLs in `FE/components/SafeLink.test.tsx`
- [ ] T044 [P] [US1] Add versioned selectors for the change events pages, form, dialogs and drawer in `packages/grafana-e2e-selectors/src/selectors/pages.ts` and `components.ts`, following the `add-e2e-selectors` skill
- [ ] T045 [US1] Build the Sources tab in `FE/admin/ChangeEventsPage.tsx` and `FE/admin/SourcesList.tsx`, add the three routes from contracts/ui.md to `public/app/routes/routes.tsx`, and add the nav translation to `public/app/core/utils/navBarItem-translations.ts` (depends on T042)
- [ ] T046 [US1] Build the source form in `FE/admin/SourceForm.tsx` with `react-hook-form`: name, type, default labels and the event-visibility statement from contracts/ui.md. Provisioned sources are read-only (depends on T042)
- [ ] T047 [P] [US1] Build the one-time credentials dialog in `FE/admin/CredentialsDialog.tsx` and per-type setup instructions in `FE/admin/SetupInstructions.tsx`, including GitHub's JSON content type. Hold credentials in component state only
- [ ] T048 [US1] Build the source detail page in `FE/admin/SourceDetail.tsx` with credential status, **Send test event** and recent deliveries with readable diagnostics (depends on T046, T047)
- [ ] T049 [US1] Add React Testing Library and MSW tests in `FE/admin/SourceForm.test.tsx` and `FE/admin/SourceDetail.test.tsx`: create shows credentials once, reopening the page does not, and the test event reports success and refusal

**Checkpoint**: US1 works alone. Deliveries are recorded and can be found in `/api/annotations?tags=change`

---

## Phase 4: User Story 2 - See what changed on dashboards, in Explore and beside alerts (Priority: P1)

**Goal**: Viewers see changes, filtered by service, environment and time, on dashboards, in Explore and on alert rules.

**Independent Test**: Quickstart scenarios 11, 13 and 15. With events for two services, open a dashboard with a `service` variable as a Viewer and confirm that markers and drawer show only the selected service.

### Tests for User Story 2 ⚠️

- [ ] T050 [P] [US2] Contract tests for contracts/read-api.md in `pkg/tests/api/changeevents/read_test.go`: a user limited to dashboard annotations gets `403`, another org's event gets `404`, `canTroubleshoot` is false for Viewers, and no response contains a raw body, ingest URL or provider error (S7)
- [ ] T051 [P] [US2] `TestIntegration*` tests in `CE/timeline/timeline_integration_test.go`: events without a service shown only for covered services (FR-024), escaped wildcards in `q`, stable paging with equal event times, a page refilled after an annotation is deleted, and forged `change` tags excluded
- [ ] T052 [P] [US2] Tests in `pkg/services/publicdashboards/internal/service/query_annotations_test.go` that a `change` tags annotation and a `changes` query return no change events with the toggle on and off, that ordinary annotations still do, and that a lookup failure fails the request (S10)

### Backend for User Story 2

- [ ] T053 [US2] Filter change events out of `FindAnnotations` in `pkg/services/publicdashboards/internal/service/query.go` using the lookup in `CE/store/lookup.go` (R15), then run `make gen-go`. This must merge before the toggle is enabled anywhere outside development
- [ ] T054 [US2] Implement filtering, coverage, paging and annotation intersection in `CE/timeline/service.go` and `CE/timeline/query.go` per R3, using data-model.md `change_event.service`, `change_event.environment`, `change_event.epoch` and `change_event.search_text`. Re-validate content from the annotation on read
- [ ] T055 [US2] Implement `GET /api/change-events` and `GET /api/change-events/{eventUid}` in `CE/api/events.go` with an explicit check of `annotations:read` on `annotations:type:organization` (depends on T054)
- [ ] T056 [US2] Add links to source create and update in `CE/sources/links.go` and `CE/store/links.go`, following data-model.md `change_source_link.kind` and `change_source_link.resource_uid` and checking edit permission on added links only (R16). Implement `GET /api/change-events/dashboard-links/{dashboardUid}` in `CE/api/dashboard_links.go`, including ancestor folders and the `dashboards:read` check. Add tests in `CE/sources/links_test.go`

### Frontend for User Story 2

- [ ] T057 [US2] Create the reading client and types in `FE/api/changeEventsApi.ts`, treating `404` as "feature absent" and `403` as "no access"
- [ ] T058 [P] [US2] Build `EventSummary` in `FE/components/EventSummary.tsx`, rendering all delivery text as React text and links through `SafeLink`, with a markup-injection test in `FE/components/EventSummary.test.tsx`
- [ ] T059 [US2] Build the drawer in `FE/drawer/ChangesDrawer.tsx`, `FE/drawer/ChangesTimeline.tsx` and `FE/drawer/ChangeEventDetails.tsx` with service, environment and text filters, paging, the FR-030 fields and `?changeEvent=<uid>`. Test filters, empty, error and deep-link states in `FE/drawer/ChangesDrawer.test.tsx` (depends on T057, T058)
- [ ] T060 [P] [US2] Define `changes_drawer_opened` in `FE/analytics/main.ts` with `defineFeatureEvents`, following `public/app/features/home/analytics/main.ts`
- [ ] T061 [US2] Add the `changes` query type to `public/app/plugins/datasource/grafana/types.ts`, `datasource.ts` and `components/AnnotationQueryEditor.tsx` per contracts/read-api.md. Read variable values directly rather than by interpolation; treat "All" or a missing variable as no filter. Extend `datasource.test.ts` and `components/AnnotationQueryEditor.test.tsx`, including values with commas and braces (depends on T057)
- [ ] T062 [US2] Implement a behaviour in `FE/dashboards/defaultChangesLayer.ts` that adds the Changes layer once when a `service` variable is added to an unsaved dashboard, and attach it in `public/app/features/dashboard-scene/scene/DashboardScene.tsx`. Observe the variable set rather than one editor, since variables can be added from several places. Test add, remove-sticks and saved-dashboard cases in `FE/dashboards/defaultChangesLayer.test.ts` (depends on T061)
- [ ] T063 [US2] Resolve linked dashboards at load time in `FE/dashboards/linkedChangesLayer.ts`, producing an unsaved layer unless the dashboard has its own Changes query, with "remove" saving a disabled query (R16). Integrate it with `public/app/features/dashboard-scene/scene/DashboardDataLayerSet.tsx` and test in `FE/dashboards/linkedChangesLayer.test.ts`. Cover v1 and v2 save models so that the unsaved layer is never written (depends on T061)
- [ ] T064 [US2] Leave the Changes layer out of snapshots in `public/app/features/dashboard-scene/serialization/transformSceneToSaveModel.ts` and `transformSceneToSaveModelSchemaV2.ts`, with cases in their test files (depends on T061)
- [ ] T065 [US2] Add the drawer button beside the time picker in `public/app/features/dashboard-scene/scene/DashboardControls.tsx`, seeded from the `service` and `env` variables. Test in `DashboardControls.test.tsx` that it is absent with the toggle off, without read access, and on public dashboards and snapshots (depends on T059)
- [ ] T066 [US2] Add the drawer button to `public/app/features/explore/ExploreToolbar.tsx`, a graph toggle that is off by default in `public/app/features/explore/Graph/GraphContainer.tsx`, and `?changeEvent=` handling in `public/app/features/explore/ExplorePage.tsx` (depends on T059)
- [ ] T067 [US2] Add an "Annotations" query type for Explore in `public/app/plugins/datasource/grafana/components/QueryEditor.tsx` with the adapter for nested `target` described in R17, and extend `components/QueryEditor.test.tsx` (depends on T061)
- [ ] T068 [US2] Build `FE/components/RecentChangesPanel.tsx` and show it in `public/app/features/alerting/unified/components/rule-viewer/Details.tsx` for rules with a literal `service` label. Read `public/app/features/alerting/unified/AGENTS.md` first. Test rules with a literal, templated and missing label in `Details.test.tsx` (depends on T058)
- [ ] T069 [US2] Add linked dashboard and folder pickers to `FE/admin/SourceForm.tsx` (depends on T056)
- [ ] T070 [P] [US2] Add `has_changes_annotation` to the dashboard-loaded interaction in `public/app/features/dashboard-scene/utils/tracking.ts`, with a case in `tracking.test.ts`

**Checkpoint**: US1 and US2 together are the first releasable increment for development instances

---

## Phase 5: User Story 5 - Stop, rotate, delete and restore a source (Priority: P2)

**Goal**: A leaked credential can be shut off at once, and an accidental deletion can be undone for 30 days.

**Independent Test**: Quickstart scenarios 7 (the `410` part), 8 and 9. Disable, delete, restore and rotate a source while sending valid deliveries.

**⚠️ Release gate**: This story must be complete before the toggle is enabled outside development, because it is the documented response to a leaked secret.

### Tests for User Story 5 ⚠️

- [ ] T071 [P] [US5] `TestIntegration*` tests for every row of the state transition table in data-model.md in `CE/sources/lifecycle_integration_test.go`, including restore with a taken name (`409`), restore at the org limit, and enable or disable from the wrong state (`409`)
- [ ] T072 [P] [US5] `TestIntegration*` tests in `CE/processing/stop_integration_test.go` that deliveries accepted before a disable or delete write nothing afterwards, and that a disable waits for a write in progress
- [ ] T073 [P] [US5] Contract tests in `pkg/tests/api/changeevents/rotate_test.go`: both secrets work after a routine rotation, `revokePrevious` rejects the old one on the next request, a second rotation discards the older value, and expiry keeps running while the source is deleted

### Backend for User Story 5

- [ ] T074 [US5] Implement enable, disable, delete and restore in `CE/sources/lifecycle.go`, each under the source row lock and audited, using data-model.md `change_source.state`, `change_source.state_before_delete`, `change_source.deleted_at`, `change_source_gap.started_at` and `change_source_gap.ended_at`
- [ ] T075 [P] [US5] Implement rotation in `CE/sources/rotate.go` with 24-hour overlap or immediate revocation. Encrypt outside the transaction and retry on a version conflict so concurrent edits are not lost
- [ ] T076 [US5] Implement purge in `CE/sources/purge.go` with everything listed in the data-model.md purge row, called from `pkg/services/cleanup/cleanup.go` under the configured retention, whether or not the toggle is on. Recorded events stay. Test in `CE/sources/purge_integration_test.go` (depends on T074)
- [ ] T077 [US5] Add the enable, disable, delete, restore and rotate routes and `?deleted=true` to `CE/api/sources.go` per contracts/sources-api.md, returning `gaps`, `deletedAt` and `purgeAt` (depends on T074, T075)

### Frontend for User Story 5

- [ ] T078 [US5] Add enable, disable, delete and rotate actions with confirmation to `FE/admin/SourceDetail.tsx` and `FE/admin/RotateCredentialModal.tsx`, offering immediate revocation and showing when a previous credential expires
- [ ] T079 [US5] Build the Recently deleted tab in `FE/admin/RecentlyDeleted.tsx` with restore, a new-name prompt on `409`, the refused period with advice to redeliver, and an offer to rotate
- [ ] T080 [US5] Test both in `FE/admin/RotateCredentialModal.test.tsx` and `FE/admin/RecentlyDeleted.test.tsx` (depends on T078, T079)

**Checkpoint**: A leaked secret can be revoked from the UI and API with immediate effect on every replica

---

## Phase 6: User Story 6 - Receive changes from several tools on one source (Priority: P2)

**Goal**: One source accepts several formats, including Argo CD through its own key.

**Independent Test**: Quickstart scenarios 10 and 18. Enable GitHub and Argo CD on one source, send one delivery of each, and confirm an Argo CD-shaped delivery to a source without it is refused.

### Tests for User Story 6 ⚠️

- [ ] T081 [P] [US6] Tests in `pkg/middleware/change_events_key_test.go` that the key is absent from `r.URL.RawQuery`, `r.RequestURI`, recorded span attributes and request log output, with and without a sub-path, with an encoded or repeated `key`, and with the toggle off; and that other paths are untouched (S3)
- [ ] T082 [P] [US6] Tests in `CE/ingest/argocd_test.go` for the Argo CD mapping rows, a missing, wrong, previous and expired key, deduplication by `id` and by body hash, and a `key` sent with a GitHub delivery being ignored
- [ ] T083 [P] [US6] Contract test in `pkg/tests/api/changeevents/formats_test.go` that GitHub and Argo CD deliveries to one source share its default labels, and that a disabled format gets `403`

### Backend for User Story 6

- [ ] T084 [US6] Implement the middleware from R7 in `pkg/middleware/change_events_key.go` and register it before `RequestTracing` in `pkg/api/http_server.go`
- [ ] T085 [US6] Implement Argo CD key verification in `CE/ingest/auth.go`, reading the key only from the request context and honouring `data-model.md` `change_source.argocd_prev_expires_at`, and the mapper in `CE/ingest/argocd.go` (depends on T084)
- [ ] T086 [US6] Allow type `argocd` and edits to `data-model.md` `change_source.formats` in `CE/sources/service.go`. Generate the key the first time Argo CD is enabled and return it once with `argocdIngestUrl`, support its rotation, and support test events for it in `CE/api/test_event.go` (depends on T085)

### Frontend for User Story 6

- [ ] T087 [US6] Add accepted formats to `FE/admin/SourceForm.tsx`, and the Argo CD template, URL-is-a-credential warning, proxy-log note and secret-reference instructions to `FE/admin/SetupInstructions.tsx`. Test in `FE/admin/SetupInstructions.test.tsx` that the key appears only in the one-time dialog

**Checkpoint**: All four formats are accepted, each with its own credential

---

## Phase 7: User Story 3 - See the commit and pull request behind a change (Priority: P2)

**Goal**: Events show commit title, author, PR and diff size, fetched only from approved provider connections.

**Independent Test**: Quickstart scenario 14, plus an event for a known commit on an approved host that shows its title, author, PR number and diff size.

### Tests for User Story 3 ⚠️

- [ ] T088 [P] [US3] Tests in `CE/enrichment/dialer_test.go`: every denied range in R13 including IPv4-mapped IPv6, a host name that resolves to a denied address, admin deny over exempt, exempt over built-in, private ranges allowed, and redirects to another scheme, host or port refused (S6)
- [ ] T089 [P] [US3] Tests in `CE/enrichment/client_test.go` with local HTTP servers: three GitLab instances each receive only their own token, an unapproved host receives no request, path traversal in the repository is refused, and slow and oversized responses are cut off
- [ ] T090 [P] [US3] Tests in `CE/enrichment/errors_test.go` that provider text is at most 2 KB, valid UTF-8 and free of the token in plain, URL-encoded and base64 form

### Backend for User Story 3

- [ ] T091 [US3] Implement connections in `CE/sources/connections.go` and `CE/store/connections.go` following data-model.md `change_source_connection.provider`, `change_source_connection.scheme`, `change_source_connection.host`, `change_source_connection.port`, `change_source_connection.allow_insecure_token` and `change_source_connection.generation`, including the token re-entry rule. Prefill `github.com` or `gitlab.com` when a create request omits connections. Add request and response fields in `CE/api/dtos.go` and tests in `CE/sources/connections_test.go`
- [ ] T092 [P] [US3] Implement the guarded transport in `CE/enrichment/dialer.go` per R13, with no environment proxy
- [ ] T093 [US3] Implement the GitHub and GitLab clients in `CE/enrichment/github.go` and `CE/enrichment/gitlab.go`, with connection matching and URL building in `CE/enrichment/client.go` and redaction in `CE/enrichment/errors.go`. Count requests in the enrichment metric (depends on T092, T091)
- [ ] T094 [P] [US3] Implement the commit cache in `CE/store/commit_cache.go` keyed by data-model.md `change_commit_cache.source_id`, `change_commit_cache.connection_uid`, `change_commit_cache.generation`, `change_commit_cache.repo` and `change_commit_cache.sha`, with 24-hour expiry based on `data-model.md` `change_commit_cache.fetched_at`. Test in `CE/store/commit_cache_integration_test.go` that sources never share entries and that a token change discards them
- [ ] T095 [US3] Add the `enrich` task in `CE/enrichment/service.go`: enqueue it with the write tasks when commits exist and enrichment is enabled, fetch once per delivery, then update each org's annotation and index row and `data-model.md` `change_delivery.enrichment_state`. Re-check the source before each provider call and update. Handle an org whose event is not written yet. Pass existing tags and text back on update, and leave text alone if it differs from `data-model.md` `change_event.written_text` (R2, R14). Test these cases in `CE/enrichment/service_integration_test.go` (depends on T093, T094)
- [ ] T096 [US3] Return commits, `moreCommits` and `enrichment` in `CE/timeline/service.go` without the reason for `unavailable`, and add commit and PR titles to `data-model.md` `change_event.search_text` (depends on T095)

### Frontend for User Story 3

- [ ] T097 [US3] Add provider connections with write-only tokens, token re-entry on address change and the plain HTTP confirmation to `FE/admin/ConnectionsField.tsx`, with tests in `FE/admin/ConnectionsField.test.tsx`
- [ ] T098 [P] [US3] Show commit and PR details, "more commits" and "commit details unavailable" in `FE/components/CommitList.tsx`, used by `EventSummary` and `ChangeEventDetails`, with tests in `FE/components/CommitList.test.tsx`

**Checkpoint**: Events gain commit context, and events still appear at once when a provider is down

---

## Phase 8: User Story 4 - Keep alerts quiet during a deploy (Priority: P2)

**Goal**: Matching alerts are silenced for the duration of a deployment and never longer than 6 hours.

**Independent Test**: Quickstart scenarios 4, 5, 6 and 7. Start and finish one deployment and confirm that only that service's alerts are silenced, and only in between.

**Gate**: Needs the Alerting squad's agreement to automated silences before merging (plan.md, Risks).

### Tests for User Story 4 ⚠️

- [ ] T099 [P] [US4] Table tests in `CE/windows/state_test.go` for every state and event pair in data-model.md's deploy window table, including late start, the 6-hour ceiling, a finish that arrives first, a duplicate delivery and test events
- [ ] T100 [P] [US4] Tests in `CE/windows/matchers_test.go` that a silence has an equality matcher for every event label (S8), and that none is created without a `service` label or deployment ID, when labels were lost to a limit, or when Alertmanager rejects a label name
- [ ] T101 [P] [US4] `TestIntegration*` tests in `CE/windows/reconciler_integration_test.go` against a real Alertmanager: a crash between create and saving the ID leaves one silence, an extension keeps its ID (R12 **verify**), a manual end is respected, and disabling, deleting or turning quiet mode off ends silences in every org

### Backend for User Story 4

- [ ] T102 [US4] Expose the existing `SilenceService` construction through an accessor in `pkg/services/ngalert/ngalert.go`, and make `pkg/services/ngalert/api/api.go` use the same instance. Handle unified alerting being disabled
- [ ] T103 [P] [US4] Implement the window store in `CE/store/windows.go` with leases, a due-for-reconcile query and an open-window count for the gauge
- [ ] T104 [US4] Implement the state machine in `CE/windows/state.go` using data-model.md `change_deploy_window.state`, `change_deploy_window.first_opened_at`, `change_deploy_window.ends_at` and `change_deploy_window.last_finish_event_time`, and matcher building in `CE/windows/matchers.go` for `data-model.md` `change_deploy_window.matchers`
- [ ] T105 [US4] Update the window row in the same transaction as the event write in `CE/processing/writer.go`, then signal the reconciler after commit. Skip starts processed more than one window length after receipt, and record diagnostics (depends on T103, T104)
- [ ] T106 [US4] Implement the reconciler in `CE/windows/reconciler.go` per R12, acting as the background identity and tracking data-model.md `change_deploy_window.silence_id` and `change_deploy_window.applied_ends_at`. Use the FR-046 comment and the `/explore?changeEvent=<uid>` link. Never call Alertmanager inside a transaction. Start it from `CE/changeeventsimpl/service.go`, idle while the toggle is off (depends on T102, T103, T104)
- [ ] T107 [US4] Accept quiet settings in `CE/sources/service.go` within data-model.md `change_source.quiet_enabled` and `change_source.quiet_window_seconds`. Mark open windows `revoked` in the same transaction when quiet mode is turned off (`CE/sources/service.go`) and on disable and delete (`CE/sources/lifecycle.go`). Purge must end any remaining silence before removing its row (`CE/sources/purge.go`). Restore must not reopen windows (depends on T103)

### Frontend for User Story 4

- [ ] T108 [US4] Add **Quiet during deploys** and the window length to `FE/admin/QuietSettings.tsx` with the two statements required by contracts/ui.md, and readable text for the window diagnostics in `FE/admin/SourceDetail.tsx`. Test in `FE/admin/QuietSettings.test.tsx`

**Checkpoint**: Alerts are quiet only during a deployment, and can notify again within 10 seconds of its finish

---

## Phase 9: User Story 7 - Feed many orgs from one source (Priority: P3)

**Goal**: One source writes to every org its editor was authorised for, and target orgs can block it.

**Independent Test**: Quickstart scenario 16. As a source manager in A and B and a Viewer in C, add B successfully and C unsuccessfully, then remove that user and confirm events still reach B.

### Tests for User Story 7 ⚠️

- [ ] T109 [P] [US7] `TestIntegration*` tests in `CE/sources/targets_integration_test.go` for every row of "Target org rules" in contracts/sources-api.md, called on the service directly (S5): a refused target saves nothing, two concurrent edits cannot bypass the comparison, a block survives removal and re-adding, and a service account is refused
- [ ] T110 [P] [US7] Contract tests in `pkg/tests/api/changeevents/targets_test.go`: events reach 15 orgs after the configuring user is deleted, a deleted or blocked org is skipped, silences open per org, and `GET /incoming` returns only the documented fields

### Backend for User Story 7

- [ ] T111 [US7] Implement the target store in `CE/store/targets.go` following data-model.md `change_source_target.active` and `change_source_target.blocked`, and make `CE/ingest/service.go` enqueue one write task per permitted org
- [ ] T112 [US7] Implement cross-org permission checks in `CE/sources/authorize.go` per R10, mirroring `AuthorizeInOrgMiddleware` in `pkg/services/accesscontrol/middleware.go`
- [ ] T113 [US7] Implement adding and removing targets, listing available target orgs, and block and unblock in `CE/sources/targets.go`, audited. Compare against the list re-read under the source row lock. Extend the checks to quiet mode, window length and default label changes in `CE/sources/service.go`. End affected windows on removal and block. Keep `data-model.md` `change_source_service.is_default` rows for each active target org (depends on T111, T112)
- [ ] T114 [US7] Add `targets`, `GET /target-orgs`, `GET /incoming`, `PUT /incoming/{uid}/block` and `/unblock` to `CE/api/targets.go`, and return `ownerOrgName` in target orgs from `CE/timeline/service.go` (depends on T113)

### Frontend for User Story 7

- [ ] T115 [US7] Add **Also post to** to `FE/admin/TargetOrgsField.tsx`, listing only `GET /target-orgs` results and hidden on single-org instances, with tests in `FE/admin/TargetOrgsField.test.tsx`
- [ ] T116 [P] [US7] Build the Incoming tab with block and unblock in `FE/admin/IncomingSources.tsx`, with tests in `FE/admin/IncomingSources.test.tsx`, and show the owning org's name in `FE/drawer/ChangeEventDetails.tsx`

**Checkpoint**: Fan-out works and each target org controls what it receives

---

## Phase 10: User Story 8 - Troubleshoot a delivery (Priority: P3)

**Goal**: A source manager can inspect and safely re-send a delivery.

**Independent Test**: Quickstart scenarios 12 and 17. View a raw delivery and copy its command as a source manager; confirm a Viewer gets neither.

### Tests for User Story 8 ⚠️

- [ ] T117 [P] [US8] Tests in `CE/api/curl_test.go` that run the generated command in a shell against a test server for each format, with bodies containing quotes, newlines, `$()`, backticks, a heredoc terminator and invalid UTF-8. Assert an identical body, a valid signature, no executed content and no credential in the command
- [ ] T118 [P] [US8] Contract tests in `pkg/tests/api/changeevents/delivery_detail_test.go`: Viewers get `403`, a source manager in a target org gets `404`, and the body is `404` once removed or once the owning org's annotation is gone (S7)

### Backend for User Story 8

- [ ] T119 [US8] Implement the command builder in `CE/api/curl.go` per R20
- [ ] T120 [US8] Implement `GET /{uid}/deliveries/{eventUid}` in `CE/api/deliveries.go` per "Delivery detail" in contracts/sources-api.md, including `bodyBase64` for bodies that are not valid UTF-8, `nosniff` and `no-store` (depends on T119)

### Frontend for User Story 8

- [ ] T121 [US8] Add **View raw delivery** and **Copy as curl** to `FE/drawer/RawDelivery.tsx`, loaded on demand and shown only when `canTroubleshoot` is true, and link to it from the deliveries in `FE/admin/SourceDetail.tsx`. Test both roles in `FE/drawer/RawDelivery.test.tsx`

**Checkpoint**: Source managers can diagnose a delivery without a support ticket

---

## Phase 11: User Story 9 - Provision and limit sources across the instance (Priority: P3)

**Goal**: Server admins provision sources from files, and limits hold for every interface.

**Independent Test**: Quickstart scenario 19, plus provisioning a source from a file, confirming it works and is read-only, and confirming the source limit is enforced.

### Tests for User Story 9 ⚠️

- [ ] T122 [P] [US9] Tests in `pkg/services/provisioning/changesources/changesources_test.go` with files in its `testdata/`: create, update, no change on a second run, `deleteChangeSources`, a short or missing credential, an unknown org, a UID already used in another org, a changed credential with and without `revokePrevious`, and errors that never contain a credential
- [ ] T123 [P] [US9] Contract tests in `pkg/tests/api/changeevents/operations_test.go`: provisioned sources reject every write, the source limit covers create and restore, `0` means unlimited, and every route is `404` with the toggle off

### Backend for User Story 9

- [ ] T124 [US9] Add an explicitly named provisioning method in `CE/sources/provisioning.go` that skips target-org permission checks, accepts supplied credentials, and sets data-model.md `change_source.provisioned` and `change_source.provisioned_from`. No HTTP handler may call it
- [ ] T125 [US9] Implement the config reader and provisioner in `pkg/services/provisioning/changesources/config_reader.go`, `types.go` and `changesources.go` for the format in contracts/sources-api.md (depends on T124)
- [ ] T126 [US9] Run it after data sources in `pkg/services/provisioning/provisioning.go`, update `provisioning_mock.go`, add the reload handler to `pkg/api/admin_provisioning.go`, its scope to `pkg/api/accesscontrol.go` and its route to `pkg/api/api.go`, then run `make gen-go`. Extend `pkg/api/admin_provisioning_test.go`. Add a commented `conf/provisioning/change-sources/sample.yaml` (depends on T125)
- [ ] T127 [P] [US9] Report sources per org by type through `usagestats.Service.RegisterMetricsFunc` in `CE/changeeventsimpl/usagestats.go`, with a test in `usagestats_test.go`
- [ ] T128 [P] [US9] Add a test in `CE/sources/audit_test.go` with a recording `AuditRecorder` that triggers every action in FR-061 and checks the acting user, org, source UID and field names, and that no credential value appears. The Enterprise implementation is outside this repository

### Frontend for User Story 9

- [ ] T129 [US9] Show the provisioned badge, hide or disable every write action, and show the limit message, in `FE/admin/SourcesList.tsx` and `FE/admin/SourceDetail.tsx`, with cases in `FE/admin/SourceDetail.test.tsx`

**Checkpoint**: All nine stories work

---

## Phase 12: Polish & Cross-Cutting Concerns

- [ ] T130 Run `make swagger-gen` and commit the updated specs in `public/`. Repeat after any later API change
- [ ] T131 [P] Run `make i18n-extract` and commit the updated `public/locales/en-US/grafana.json`
- [ ] T132 [P] Add a test in `pkg/tests/api/changeevents/leak_test.go` that runs create, ingest, failure, rotation and enrichment with debug logging and tracing on, then searches logs, spans, metrics, annotations and every non-credential response for each secret, key and token (FR-006, SC-006)
- [ ] T133 [P] Add a Playwright test in `e2e-playwright/various-suite/change-events.spec.ts`: create a source, send a test event, and find it in the drawer of a dashboard with a `service` variable
- [ ] T134 [P] Add a development dashboard with a `service` variable and the Changes annotation in `devenv/dev-dashboards/annotations/change-events.json`, and list it in `devenv/jsonnet/dev-dashboards.libsonnet`
- [ ] T135 [P] Read `docs/AGENTS.md`, then write `docs/sources/administration/change-events/` covering setup per tool, the leaked-credential response and replacing hand-built CI steps (FR-063). Include the limits in plan.md's risk table: no proxy support, service accounts and target orgs, and labels that prevent a silence from matching
- [ ] T136 [P] Add `docs/sources/developer-resources/api-reference/http-api/change_events.md`, and document the settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, the file format in `docs/sources/administration/provisioning/index.md`, and the actions and roles under `docs/sources/administration/roles-and-permissions/access-control/`
- [ ] T137 [P] Write a load script in `devenv/docker/loadtest/change_events_test.js` and run quickstart.md's load check on PostgreSQL and MySQL. Record the results against SC-002 and SC-003 in the PR
- [ ] T138 Review the implementation against S1–S11 in `specs/001-change-events/plan.md`, listing the test that covers each in the PR. Add any that is missing
- [ ] T139 Run `make lint-go`, `pnpm lint`, `pnpm typecheck` and `pnpm prettier:write`, and the automated tests in quickstart.md on SQLite, MySQL and PostgreSQL
- [ ] T140 Run all 19 scenarios in `specs/001-change-events/quickstart.md` by hand and record the results in the PR (depends on all earlier tasks)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Phase 1 Setup ─► Phase 2 Foundational ─► US1 ─┬─► US2 ─┬─► US8 (drawer buttons)
                                              │        └─► US3 (commit details in the drawer)
                                              ├─► US5 ───► US4 (ending silences on disable and delete)
                                              ├─► US6
                                              └─► US7 ◄─── US4 (silences in target orgs)
US1, US3–US7 ─► US9 (the file format covers all their settings, and limits apply to restore) ─► Polish
```

| Story | Needs | Can be tested without |
|---|---|---|
| US1 | Phase 2 | Every other story |
| US2 | US1 backend, or index rows and annotations seeded in tests | US3–US9 |
| US5 | US1 | US2, US3, US4, US6–US9 |
| US6 | US1. Rotating the Argo CD key also needs US5 | US2–US4, US7–US9 |
| US3 | US1; US2 for display | US4–US9 |
| US4 | US1, US5; US2 for the event link target | US3, US6–US9 |
| US7 | US1; US4 for silences in target orgs | US3, US5, US6, US8, US9 |
| US8 | US1; US2 for the drawer | US3–US7, US9 |
| US9 | US1, US3–US7 | US2, US8 |

### Gates

- T053 (public dashboard filter) and all of US5 must merge before the toggle is enabled outside development.
- T084 must merge before or with T086, so no Argo CD key exists that can be logged.
- US4 must not merge without the Alerting squad's agreement. No other story except US7's silence behaviour and US9's quiet setting waits for it.
- Get human approval before every `git push` (`AGENTS.md`).

### Within each story

- Tests first, confirmed failing, then store, service, API and frontend
- Backend PRs merge before the frontend PRs that use them. The frontend must tolerate `404`
- Run `make gen-go` after any constructor change

### Shared files that prevent parallel work

| File | Touched by |
|---|---|
| `CE/sources/service.go` | US1, US6, US4, US7 |
| `CE/processing/writer.go` | US1, US4 |
| `CE/ingest/auth.go` | US1, US6 |
| `CE/ingest/service.go` | US1, US7 |
| `CE/timeline/service.go` | US2, US3, US7 |
| `FE/admin/SourceForm.tsx`, `FE/admin/SourceDetail.tsx` | Most stories |
| `pkg/services/cleanup/cleanup.go` | US1, US5 |

---

## Parallel Examples

```text
Foundational  T009, T010   and   T012, T013, T014, T015, T016, T017, T018
US1 tests     T020, T021, T022, T023, T024
US1 backend   T026, T029, T031, T032, T034, T041
US1 frontend  T043, T044, T047
US2           T050, T051, T052   then   T058, T060, T070
US5           T071, T072, T073
US6           T081, T082, T083
US3           T088, T089, T090   then   T092, T094
US4           T099, T100, T101
US7           T109, T110
US8           T117, T118
US9           T122, T123   then   T127, T128
Polish        T131, T132, T133, T134, T135, T136, T137
```

After US1, one developer can take US2 while another takes US5 and then US6.

---

## Implementation Strategy

### MVP

1. Complete Phases 1 and 2.
2. Complete US1 and validate it with quickstart scenarios 1, 2, 3 and 12. Changes are recorded and visible through existing annotation queries.
3. Stop and validate on a development instance only.

### First version for users

US1, US2 and US5. US2 delivers the outcome users asked for, and US5 plus the public dashboard filter are required before anyone outside development uses it.

### Incremental delivery

1. US6 adds Argo CD and mixed tools.
2. US3 adds commit context.
3. US4 adds quiet mode once the Alerting squad agrees. It can move without blocking the rest.
4. US7, US8 and US9 serve larger installations.
5. Polish, then public preview.

Every step leaves `main` releasable with the toggle off.

---

## Notes

- Decisions D1–D13 in spec.md await confirmation. Reversing D1, D3 or D9 would mainly change US5, US6 and US7.
- Turning the toggle on by default in 14.0 (FR-058), the Terraform provider and the Enterprise audit implementation are separate work.
- SC-008, SC-009 and SC-010 are measured after release; T060, T070 and T127 supply the data available from this repository.

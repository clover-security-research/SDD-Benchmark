---
description: "Task list for the Change Events feature"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new functionality, and each contract lists its own contract tests. Within a story, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story. Stories of equal priority follow the delivery order in plan.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US9)
- "Contract" means the file under `specs/001-change-events/contracts/`. R1 to R20 are sections of research.md.

## Path Conventions

- **Service**: `pkg/services/changeevents/`, with the implementation in `pkg/services/changeevents/changeeventsimpl/`, shortened to `impl/` below
- **Integration tests**: `pkg/tests/api/changeevents/`, shortened to `itest/` below
- **Frontend**: `public/app/features/change-events/`, shortened to `fe/` below
- All other paths are relative to the repository root

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here.

1. **Order of the P2 stories**: US4, US5, then US3. All three are P2, and plan.md requires the off switch before quiet.
2. **Unfinished settings are refused, not stored**: Until the story that implements a setting is complete, the sources API answers `400` for it. This covers `quiet.enabled` (US5), `providers` (US3), `type: argocd` and `argocdEnabled` (US6), and `targetOrgIds` (US7). Otherwise a source could be saved with a setting that does nothing, or with a target org nobody checked. The implementing task removes the refusal.
3. **A few files beyond the plan's tree**: `silences.go`, `reconciler.go`, `enricher.go` and `store_events.go` split work that plan.md places in `windows.go`, `enrichment/` and `store.go`, so that tasks conflict less.
4. **All nine tables are created together** in the foundational phase, so the migration is reviewed once and stories do not each need one.
5. **Backend and frontend are separate PRs** (`AGENTS.md`). Tasks in each story are grouped that way, with the backend first.

## Decisions made while implementing

1. **T029**: `IngestCredential` wraps the whole server handler in `pkg/api/http_server.go` instead of being router middleware, because router middleware runs only after a route has matched.
2. **T058**: The drawer button is rendered by `public/app/features/dashboard-scene/scene/DashboardControls.tsx`, not `new-toolbar/Actions.tsx`, which dashboards no longer show with the default `dashboardNewLayouts`.
3. **T118**: The guide is `docs/sources/administration/change-events/_index.md`, not `index.md`, because it has a child page.
4. **T112 to T117**: A source that a file deletes becomes an ordinary one in **Recently deleted**. An organization that stopped a provisioned source is not added again until it has been taken out of the file and put back.
5. **T040**: Calls that return one-time credentials are thunks that are never tracked, so the credentials do not enter the store.
6. **T125**: In the `proxy-all` phase of the annotation migration, change events are still read from the legacy store, because they are always written there.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [X] T001 Create `pkg/services/changeevents/changeevents.go` with the service interfaces used by other packages (source management, event reading, ingest), and an empty `Service` in `pkg/services/changeevents/changeeventsimpl/service.go`, following the layout of `pkg/services/correlations/`
- [X] T002 [P] Add the `changeEvents` toggle to `pkg/services/featuremgmt/registry.go` (public preview, expression `false`, `Generate` with `LegacyGo`, `LegacyFrontend` and `React`, owner `@grafana/grafana-backend-services-squad`; R17, FR-059), then run `make gen-feature-toggles`
- [X] T003 [P] Add the `[change_events]` section to `conf/defaults.ini` and, commented out, to `conf/sample.ini`. Parse it in `pkg/setting/setting_change_events.go`, load it from `pkg/setting/setting.go`, and test defaults, `0 = unlimited`, and invalid values in `pkg/setting/setting_change_events_test.go` (contract `configuration.md`)
- [X] T004 [P] Add the new backend, frontend, test and `conf/provisioning/change-sources/` paths to `.github/CODEOWNERS` with the default owner from item 5 of "Needs confirmation" in research.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, types, permissions, credential storage and wiring that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tables and types

Column types, nullability, enum values, defaults and indexes come only from data-model.md. Each task adds both the migration and the matching xorm struct. The migration tasks edit the same files, so they run in order.

- [X] T005 Create `pkg/services/sqlstore/migrations/change_events_mig.go` with the `change_source` and `change_source_target` tables and indexes, call it at the end of `AddMigration` in `pkg/services/sqlstore/migrations/migrations.go`, and add the structs and enum constants to `pkg/services/changeevents/models.go`. Fields as defined in data-model.md: `change_source.id`, `change_source.uid`, `change_source.org_id`, `change_source.name`, `change_source.type`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.linked_folders`, `change_source.argocd_enabled`, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`, `change_source.state`, `change_source.state_before_delete`, `change_source.deleted_at`, `change_source.deleted_by`, `change_source.delete_marker`, `change_source.last_gap_from`, `change_source.last_gap_to`, `change_source.generation`, `change_source.write_seq`, `change_source.version`, `change_source.provisioned_from`, `change_source.created`, `change_source.created_by`, `change_source.updated`, `change_source.updated_by`, `change_source_target.id`, `change_source_target.source_id`, `change_source_target.org_id`, `change_source_target.state`, `change_source_target.added_by`, `change_source_target.created`, `change_source_target.updated`
- [X] T006 Add the `change_source_credential` and `change_source_provider` tables, indexes and structs to `pkg/services/sqlstore/migrations/change_events_mig.go` and `pkg/services/changeevents/models.go`. Fields as defined in data-model.md: `change_source_credential.id`, `change_source_credential.source_id`, `change_source_credential.kind`, `change_source_credential.encrypted_value`, `change_source_credential.is_current`, `change_source_credential.expires_at`, `change_source_credential.created`, `change_source_credential.created_by`, `change_source_provider.id`, `change_source_provider.source_id`, `change_source_provider.uid`, `change_source_provider.kind`, `change_source_provider.scheme`, `change_source_provider.host`, `change_source_provider.port`, `change_source_provider.encrypted_token`
- [X] T007 Add the `change_delivery` and `change_enrichment` tables, indexes and structs to `pkg/services/sqlstore/migrations/change_events_mig.go` and `pkg/services/changeevents/models.go`. Fields as defined in data-model.md: `change_delivery.id`, `change_delivery.source_id`, `change_delivery.source_generation`, `change_delivery.event_uid`, `change_delivery.dedupe_key`, `change_delivery.format`, `change_delivery.event_type`, `change_delivery.body`, `change_delivery.normalized`, `change_delivery.received_at`, `change_delivery.last_received_at`, `change_delivery.repeat_count`, `change_delivery.state`, `change_delivery.enrich_state`, `change_delivery.attempts`, `change_delivery.next_attempt_at`, `change_delivery.lease_until`, `change_delivery.lease_owner`, `change_delivery.provider_excerpts`, `change_enrichment.id`, `change_enrichment.source_id`, `change_enrichment.cache_key`, `change_enrichment.result`, `change_enrichment.fetched_at`
- [X] T008 Add the `change_event` table, indexes and struct, including the kind and quiet-reason constants, to `pkg/services/sqlstore/migrations/change_events_mig.go` and `pkg/services/changeevents/models.go`. Fields as defined in data-model.md: `change_event.id`, `change_event.org_id`, `change_event.uid`, `change_event.annotation_id`, `change_event.source_org_id`, `change_event.source_uid`, `change_event.source_name`, `change_event.kind`, `change_event.is_test`, `change_event.event_time`, `change_event.time_reported`, `change_event.received_at`, `change_event.labels`, `change_event.service`, `change_event.env`, `change_event.deployment_id`, `change_event.deployment_key`, `change_event.repository_url`, `change_event.links`, `change_event.commits`, `change_event.quiet_status`, `change_event.quiet_reason`
- [X] T009 Add the `change_deployment` and `change_window` tables, indexes and structs to `pkg/services/sqlstore/migrations/change_events_mig.go` and `pkg/services/changeevents/models.go`. Fields as defined in data-model.md: `change_deployment.id`, `change_deployment.source_id`, `change_deployment.deployment_key`, `change_deployment.cycle_started_at`, `change_deployment.last_terminal_at`, `change_window.id`, `change_window.uid`, `change_window.source_id`, `change_window.org_id`, `change_window.deployment_key`, `change_window.event_uid`, `change_window.matchers`, `change_window.starts_at`, `change_window.ends_at`, `change_window.limit_at`, `change_window.state`, `change_window.silence_id`, `change_window.revision`, `change_window.next_attempt_at`, `change_window.lease_until`
- [X] T010 Regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with the command in `migration_ids_golden_test.go`, in the same commit as the migration, and confirm that only new IDs were appended. Run the migrations on SQLite, MySQL and PostgreSQL. **Human sign-off is required before this merges** (plan.md, Complexity Tracking); work on the branch can continue meanwhile

### Shared building blocks

- [X] T011 [P] Define the `errutil` errors with the message IDs from contracts `ingest.md` and `change-sources-api.md` in `pkg/services/changeevents/errors.go`
- [X] T012 [P] Define `changesources:read` and `changesources:write` and declare the fixed roles `fixed:changesources:reader` and `fixed:changesources:writer`, granted to Admin, in `pkg/services/changeevents/accesscontrol.go` (FR-058)
- [X] T013 [P] Create `impl/metrics.go` with the deliveries counter and processing-delay histogram, registered with `promauto.With(reg)`, and test the fixed label values in `impl/metrics_test.go`. Read `contribute/backend/instrumentation.md` first (contract `configuration.md`, FR-060)
- [X] T014 [P] Create `impl/audit.go`, which writes one structured entry per administrative action from logger `changeevents.audit`, never with a secret (contract `configuration.md`, FR-062)
- [X] T015 [P] Implement label merging and validation in `impl/labels.go` with table tests in `impl/labels_test.go`: empty values count as absent, `change_*` is dropped from deliveries and refused in settings, limits and tag budget as in R8, and the tag projection replaces `:` in values with `_` (R3). The rules for `change_source.default_labels` and `change_event.labels` are in data-model.md, section Labels (FR-022, FR-023)
- [X] T016 Implement `impl/store.go`: source reads and writes, optimistic locking on `change_source.version`, and the stop fence (`UPDATE ... SET write_seq = write_seq + 1 WHERE id = ? AND state = 'active' AND generation = ?`, R9) as a helper that every writing transaction must use. Cover both in `impl/store_test.go`
- [X] T017 Implement `impl/credentials.go` with tests in `impl/credentials_test.go`: generate, encrypt with `secrets.Service` before the transaction opens, list valid credentials, rotate with a 24-hour overlap, revoke, and constant-time comparison. Lengths and validity follow `change_source_credential.encrypted_value`, `change_source_credential.is_current` and `change_source_credential.expires_at` in data-model.md (R7)
- [X] T018 [P] Register rotators for `change_source_credential.encrypted_value` and `change_source_provider.encrypted_token` in `pkg/services/secrets/migrator/migrator.go`, and test that re-encryption and rollback keep both readable, including a null token
- [X] T019 Wire the service in `pkg/server/wire_core.go` and `pkg/registry/backgroundsvcs/background_services.go`, then run `make gen-go`. In `impl/service.go`, add the `Run` loop and a toggle check evaluated through OpenFeature on each request (`404` when off) and each worker cycle (R17). Test both in `impl/service_test.go`
- [X] T020 Register org deletion through `RegisterDelete` (`pkg/services/org/orgdelete`) in `impl/service.go`, removing the org's rows from the four tables listed in data-model.md, "Changes to existing data", with a test in `impl/service_test.go`

**Checkpoint**: Migrations run on all databases, Grafana starts with the toggle on or off, and no routes do anything yet

---

## Phase 3: User Story 1 - Connect a CI/CD tool and receive changes (Priority: P1) 🎯 MVP

**Goal**: Dana creates a source, pastes its URL and secret into GitHub, GitLab or any CI, and the next delivery is recorded within seconds.

**Independent Test**: Create a GitHub source, send a signed deployment delivery, and confirm that one event with the right kind, time and labels is recorded. Repeat with a bad signature and confirm that nothing is recorded.

### Tests for User Story 1 ⚠️

- [X] T021 [P] [US1] Integration tests for the sources API in `itest/sources_test.go`: every route as Viewer, Editor and Admin; create, update, disable and delete; stale `version`; name conflict; source limit; and a full-body search proving that no response except the one-time ones contains a secret
- [X] T022 [P] [US1] Integration tests for ingest in `itest/ingest_test.go`: the GitHub, GitLab and Generic parts of the contract tests in `ingest.md`, the order of status codes, `202` for unsupported events, duplicates, source-default label merging, and 1,000 failed attempts not blocking a valid delivery
- [X] T023 [P] [US1] Integration test for the stop guarantee in `itest/stop_test.go`, on all databases: disable and delete a source while deliveries are being accepted and processed, and assert that no event is written after the call returns (SC-004)
- [X] T024 [P] [US1] Add recorded GitHub, GitLab and Generic payloads to `impl/formats/testdata/`, with table tests for every row of the mapping table in contract `ingest.md` in `impl/formats/formats_test.go` and a fuzz test per parser

### Backend for User Story 1

- [X] T025 [US1] Implement create, get, list, update (including enable and disable) and delete in `impl/sources.go`, with the transitions and same-transaction effects from data-model.md for `change_source.state`, `change_source.generation`, `change_source.state_before_delete`, `change_source.deleted_at` and `change_source.delete_marker`. Pending deliveries become `discarded`. Apply the validation rules, the source limit, and the refusals in decision 2. The type never changes how a delivery is authenticated (FR-001 to FR-004, FR-008, FR-046)
- [X] T026 [US1] Expose those operations and `credentials/signing/rotate` (24-hour overlap only) in `impl/api_sources.go` with Swagger annotations, `newCredentials` with `Cache-Control: no-store`, the status codes from contract `change-sources-api.md`, and an audit entry per action
- [X] T027 [P] [US1] Implement format recognition and the GitHub, GitLab and Generic parsers in `impl/formats/formats.go`, `github.go`, `gitlab.go` and `generic.go`. Parsers return kind, time, message, labels, deployment identity key (R11), repository, commits and links. Message, link and commit limits follow `change_event.links`, `change_event.commits` and the Rules list for `change_event` in data-model.md. Anything recognised as Argo CD is reported as such, so that the ordinary URL can refuse it (FR-011, FR-020 to FR-022, FR-024)
- [X] T028 [P] [US1] Implement `impl/ratelimit.go` with `synctest` tests in `impl/ratelimit_test.go`: a bucket per source plus the count of deliveries stored in the last minute, and a separate failed-authentication bucket checked only after authentication fails (R15, FR-017)
- [X] T029 [P] [US1] Create `pkg/middleware/ingest_credential.go`, which moves the Argo CD credential from `URL.Path`, `URL.RawPath` and `RequestURI` into the request context, and register it before `RequestTracing` in `pkg/api/http_server.go`. Test in `pkg/middleware/ingest_credential_test.go` with and without a sub-path and with escaped characters, asserting that the credential is absent from logs, spans and errors (R6, FR-014)
- [X] T030 [US1] Implement `impl/ingest.go` and the route in `impl/api_ingest.go`, with checks in the order given in R5 and contract `ingest.md`. Read the source from the database for every delivery, and authenticate before recording or acknowledging anything. Handle duplicates as in R10, using `change_delivery.dedupe_key`, `change_delivery.repeat_count` and `change_delivery.last_received_at` as defined in data-model.md. Write one log entry and one metric per delivery, without body or credentials (FR-009 to FR-019, FR-061)
- [X] T031 [US1] Implement `impl/worker.go`: claim deliveries with a conditional update and a lease, wake on a local signal and a one-second poll, and write the annotation and `change_event` rows in one transaction that starts with the stop fence. Store `annotation.text` HTML-escaped, `annotation.data` with only the event UID, and the tags from contract `change-events-api.md`. Retry the whole transaction on tag conflicts. Set `change_event.event_time` and `change_event.time_reported` by the rules in data-model.md. Take the list of orgs from one function in `impl/targets.go`, which for now returns only the owning org (R3, R9)
- [X] T032 [US1] Test the worker in `impl/worker_test.go` with `synctest`: lease expiry after a crash, two workers claiming one row, retries, and discarding when `generation` has changed
- [X] T033 [US1] Implement `POST /api/change-sources/:uid/test` in `impl/api_sources.go`. It signs a Generic delivery with `test: true` and passes it through the same ingest handler. The event is marked as a test, goes only to the owning org, and `409` is returned for a disabled source (FR-007)
- [X] T034 [P] [US1] Report `stats.change_sources.<type>.count` and `stats.change_sources.orgs.count` from `impl/usagestats.go`, with a test in `impl/usagestats_test.go` (FR-063)
- [X] T035 [P] [US1] Add the page routes `/admin/change-events`, `/admin/change-events/new` and `/admin/change-events/:uid` to `pkg/api/api.go`, and the navigation entry under **Plugins and data** to `pkg/services/navtree/navtreeimpl/admin.go`, both behind the toggle and `changesources:read`
- [X] T036 [US1] Run `make swagger-gen` and commit the updated `public/api-merged.json`, `public/openapi3.json` and any generated client files

### Frontend for User Story 1

- [X] T037 [US1] Create the RTK Query API for sources in `fe/api/changeSourcesApi.ts` and register its reducer and middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`. One-time credentials must not stay in the cache
- [X] T038 [US1] Create the administration page with the **Sources** tab in `fe/admin/ChangeSourcesPage.tsx`. Register the lazy routes in `public/app/routes/routes.tsx` and the title in `public/app/core/utils/navBarItem-translations.ts`, behind the generated toggle hook
- [X] T039 [US1] Create the source form in `fe/admin/ChangeSourceForm.tsx`: name, type, default labels, linked dashboards and folders, enabled state, delete with explanation, rotate, **Send test event**, and a read-only view without write permission
- [X] T040 [P] [US1] Create the one-time secret panel and the setup steps for GitHub, GitLab and Generic, including the ready-made signing step, in `fe/admin/OneTimeCredentials.tsx` and `fe/admin/SetupInstructions.tsx`
- [X] T041 [US1] Test the page, form, one-time secret and permission states in `fe/admin/ChangeSourcesPage.test.tsx` and `fe/admin/ChangeSourceForm.test.tsx`, using the `frontend-testing-strategy` skill
- [X] T042 [US1] Add selectors to `packages/grafana-e2e-selectors/src/selectors/pages.ts` and a Playwright flow that sets up a source and sends a test event in `e2e-playwright/various-suite/change-events.spec.ts`

**Checkpoint**: Quickstart scenario 1 passes. Until the read API exists, check events with `/api/annotations?tags=change`

---

## Phase 4: User Story 2 - See what changed on dashboards (Priority: P1)

**Goal**: Mei sees the changes for a dashboard's service as markers and in a drawer, in Explore and on alert rules, while public visitors see none.

**Independent Test**: With events for two services recorded, open a dashboard whose `service` variable selects one of them as a Viewer, and confirm that only the relevant markers and timeline entries appear.

### Tests for User Story 2 ⚠️

- [X] T043 [P] [US2] Integration tests for the read API in `itest/events_test.go`: all contract tests in `change-events-api.md` except public dashboards, plus each filter, paging, service coverage through recent events and through linked dashboards, an unreadable `dashboardUID`, and permission failures
- [X] T044 [P] [US2] Integration test in `itest/public_dashboards_test.go`: a public dashboard with annotations on and queries for `change`, `service:payments-api`, a label tag and type `changes` returns no change events, also after a user removes the `change` tag and with the toggle off, while ordinary annotations are still returned (FR-030)

### Backend for User Story 2

- [X] T045 [US2] Add `ExcludeChangeEvents` to `ItemQuery` in `pkg/services/annotations/models.go` and the `NOT EXISTS` condition to `pkg/services/annotations/annotationsimpl/xorm_store.go`, with a test in `pkg/services/annotations/annotationsimpl/xorm_store_test.go` showing that the default query is unchanged (R4)
- [X] T046 [US2] In `FindAnnotations` in `pkg/services/publicdashboards/internal/service/query.go`, set `ExcludeChangeEvents` and skip queries of type `changes`, with unit tests in `query_annotations_test.go`. **This must merge before the toggle is enabled for anyone outside the team**
- [X] T047 [P] [US2] Extend `legacyToMerge` in `pkg/services/annotations/annotationsapi/migration_repository.go` so that in `proxy-all` it also merges annotations that have a `change_event` row, including for `query.Type == "annotation"`, with tests in `migration_repository_test.go` (R3)
- [X] T048 [US2] Implement event queries in `impl/store_events.go` as an inner join with `annotation`, which is authoritative for existence, time and text. Unescape the text, and include filters, paging and the rule in data-model.md, "Services covered by a source" (FR-025, FR-027)
- [X] T049 [US2] Expose `GET /api/change-events`, `/:uid` and `/linked-dashboards/:dashboardUID` in `impl/api_events.go` with the permissions and response shape in contract `change-events-api.md`, and run `make swagger-gen`. `canViewDelivery` is computed per caller (FR-029, FR-032)
- [X] T050 [US2] Implement the cleanup job in `impl/cleanup.go`, every 10 minutes under `serverlock` and in batches, for raw deliveries, expired credentials and events without an annotation, as listed in data-model.md, Retention. Never delete a `change_event` row while its annotation exists. Test in `impl/cleanup_test.go` (FR-034)
- [X] T051 [P] [US2] Add the `/change-events/:uid` page route to `pkg/api/api.go`, requiring permission to read organization annotations

### Frontend for User Story 2

- [X] T052 [US2] Create the RTK Query endpoints for events in `fe/api/changeEventsApi.ts`
- [X] T053 [US2] Add `GrafanaAnnotationType.Changes` to `public/app/plugins/datasource/grafana/types.ts`, read `/api/change-events` for it in `datasource.ts`, and offer it in `components/AnnotationQueryEditor.tsx`. Send several selected values as repeated parameters, and handle "All" as in R18. Extend `datasource.test.ts` and `components/AnnotationQueryEditor.test.tsx`
- [X] T054 [P] [US2] Create a plain-text tooltip in `fe/annotation/ChangeEventTooltip.tsx` and use it for change events from `public/app/plugins/panel/timeseries/plugins/annotations/AnnotationTooltip.tsx` and `AnnotationTooltipCluster.tsx`. Test that markup is shown literally and that a `javascript:` link is not clickable (FR-026)
- [X] T055 [US2] Create the layer helpers in `fe/annotation/changesLayer.ts` and apply them in `public/app/features/dashboard-scene/`: add the layer when `service` first appears on an unsaved dashboard, and when a linked dashboard loads, without marking it changed. If an editor removes it from a linked dashboard, save a disabled, hidden entry. Test both V1 and V2 round trips, templates and imports in `fe/annotation/changesLayer.test.ts`. Read `public/app/features/dashboard-scene/AGENTS.md` first (FR-028)
- [X] T056 [P] [US2] Remove frames and queries of the Changes layer when a snapshot is built, starting from `trimDashboardForSnapshot` in `public/app/features/dashboard-scene/serialization/transformSceneToSaveModel.ts` and the V2 equivalent in `transformSceneToSaveModelSchemaV2.ts`, with tests beside each (R4)
- [X] T057 [US2] Create `fe/drawer/ChangesDrawer.tsx`, `ChangesTimeline.tsx` and `ChangeEventDetail.tsx` with service, environment, kind and text filters, load more on demand, and the event detail from FR-031. Report `grafana_changes_drawer_opened` with `origin`. Test in `fe/drawer/ChangesDrawer.test.tsx`
- [X] T058 [US2] Add the drawer button to the dashboard toolbar in `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx`, starting with the dashboard's current service, environment and time range, and hide it on public dashboards and snapshots
- [X] T059 [P] [US2] Add the drawer button to `public/app/features/explore/ExploreToolbar.tsx`, and a "Show changes" control, off by default, that passes frames to the `annotations` prop of `GraphContainer` in `public/app/features/explore/Explore.tsx`. Test both in a new `public/app/features/explore/ExploreChanges.test.tsx`
- [X] T060 [P] [US2] Add the "Recent changes" section for rules with a `service` label, last 6 hours, to `public/app/features/alerting/unified/components/rule-viewer/Details.tsx`, with tests in `Details.test.tsx`. Read `public/app/features/alerting/unified/AGENTS.md` first
- [X] T061 [US2] Create the single-event page `fe/ChangeEventPage.tsx` from the drawer's event detail and register `/change-events/:uid` in `public/app/routes/routes.tsx`
- [X] T062 [P] [US2] Report whether a loaded dashboard has the Changes annotation, in the existing dashboard-loaded interaction in `public/app/features/dashboard-scene/utils/tracking.ts` (FR-063)
- [X] T063 [US2] Add selectors and a Playwright flow for viewing changes as a Viewer to `e2e-playwright/various-suite/change-events.spec.ts`

**Checkpoint**: Quickstart scenarios 1 and 2 pass. This is the minimum viable product

---

## Phase 5: User Story 4 - Stop and restore a source (Priority: P2)

**Goal**: A leaked secret is contained immediately, and an accidental delete can be undone.

**Independent Test**: Delete a source, send a valid delivery, and confirm that it is refused and nothing is written. Restore the source, and confirm that deliveries work again and earlier events are intact.

### Tests for User Story 4 ⚠️

- [X] T064 [P] [US4] Integration tests in `itest/lifecycle_test.go`: `410` after disable and delete, restore to the previous state, restore with a taken name (`409`) and over the source limit (`422`), the recorded gap, old secrets accepted within 24 hours but refused after revocation, and revoked or expired credentials staying invalid after restore

### Backend for User Story 4

- [X] T065 [US4] Implement restore in `impl/sources.go`, using `change_source.state_before_delete`, `change_source.last_gap_from` and `change_source.last_gap_to` as defined in data-model.md, with an optional new name and the source limit check (FR-048, FR-049)
- [X] T066 [US4] Add immediate revocation at rotation and `revoke-previous` to `impl/credentials.go`, by deleting the superseded rows (FR-006)
- [X] T067 [US4] Expose restore, `state=deleted`, `revokePrevious` and `revoke-previous` in `impl/api_sources.go` with audit entries, and run `make swagger-gen`
- [X] T068 [US4] Add the purge of sources past `deleted_source_retention` to `impl/cleanup.go`, removing everything that data-model.md lists for the purge transition and keeping events. Write a `purge` audit entry and test in `impl/cleanup_test.go` (FR-047)

### Frontend for User Story 4

- [X] T069 [US4] Add the **Recently deleted** tab and the restore dialog, with the refused period and advice to re-send, in `fe/admin/RecentlyDeletedTab.tsx`, and a new name field when the name is taken. Test in `fe/admin/RecentlyDeletedTab.test.tsx`
- [X] T070 [US4] Add "Revoke the old one now" to the rotate dialog and **Revoke previous now** while an old credential is valid to `fe/admin/ChangeSourceForm.tsx`, with tests in `fe/admin/ChangeSourceForm.test.tsx`

**Checkpoint**: Quickstart scenario 4 passes, except ending silences, which US5 adds

---

## Phase 6: User Story 5 - Quiet during deploys (Priority: P2)

**Goal**: Alerts for the service being deployed stay quiet during its rollout and resume as soon as it ends.

**Independent Test**: With the setting on, send a start event for one service and confirm that only that service's alerts are silenced. Send the matching finish and confirm that the silence ends.

### Tests for User Story 5 ⚠️

- [X] T071 [US5] Pin the behaviour of the embedded Alertmanager when an expired silence is updated, in `impl/silences_test.go`. If it differs from R12, correct R12 and the reconciler tasks below before continuing
- [X] T072 [P] [US5] `synctest` tests with a fake Alertmanager in `impl/windows_test.go`: every row of the window state table in data-model.md, each of the five opening conditions, a crash between every two steps, out-of-order deliveries, the six-hour limit across repeated starts, and a failure in one org not affecting another
- [X] T073 [P] [US5] Integration tests in `itest/quiet_test.go` against the embedded Alertmanager: exact matchers, no silence without `service`, an alert missing one label still firing, a finish ending the silence within 10 seconds, disabling or deleting the source and turning quiet off ending it, and a hand-removed silence not returning

### Backend for User Story 5

- [X] T074 [US5] Define a small silence interface and its `MultiOrgAlertmanager` implementation in `impl/silences.go`, with the creator `change-window:<uid>`, the comment from FR-039 and a link to `/change-events/:uid` with `orgId`. A nil Alertmanager gives the reason `alerting_unavailable` (R12)
- [X] T075 [US5] Implement the window rules in `impl/windows.go` and call them from the transaction in `impl/worker.go`. Maintain `change_deployment.cycle_started_at` and `change_deployment.last_terminal_at` whether or not quiet is on. Set `change_window.starts_at`, `change_window.ends_at`, `change_window.limit_at` and `change_window.state`, and record `change_event.quiet_status` and `change_event.quiet_reason`, all as defined in data-model.md (FR-035 to FR-038)
- [X] T076 [US5] In `impl/ingest.go`, let an identical start extend a window in state `opening` or `open`, in the same transaction that counts the repeat and under the stop fence. It never opens a window (R10)
- [X] T077 [US5] Implement the reconciler in `impl/reconciler.go` and run it from `impl/service.go`. It creates, extends and ends silences from the stored state, guarded by `change_window.revision`, and handles every case in the R12 table. A window whose source no longer exists is treated as `closing`
- [X] T078 [US5] Mark open windows `closing` in the same transaction as disable, delete and turning quiet off, in `impl/sources.go` (FR-040)
- [X] T079 [US5] Accept `quiet` in the sources API in `impl/sources.go`, validating `change_source.quiet_enabled` and `change_source.quiet_window_seconds` as defined in data-model.md, and report failures such as unavailable alerting in `problems` in `impl/api_sources.go`
- [X] T080 [P] [US5] Add the `grafana_change_events_open_windows` gauge to `impl/metrics.go`, and the removal of finished deployments and windows to `impl/cleanup.go`. Unfinished deployments must be kept, because they hold the six-hour limit

### Frontend for User Story 5

- [X] T081 [US5] Add the **Quiet during deploys** settings with the explanations from contract `ui.md`, and the list of `problems`, to `fe/admin/ChangeSourceForm.tsx`, with tests in `fe/admin/ChangeSourceForm.test.tsx`
- [X] T082 [P] [US5] Show whether a window was opened, or a readable reason for each quiet code, in `fe/drawer/QuietStatus.tsx`, and use it in `fe/drawer/ChangeEventDetail.tsx`, with tests in `fe/drawer/QuietStatus.test.tsx` (FR-031)

**Checkpoint**: Quickstart scenario 5 passes, and deleting a source ends its open silences (scenario 4)

---

## Phase 7: User Story 3 - Understand a change without leaving Grafana (Priority: P2)

**Goal**: A marker shows the commit title, author, PR and diff size.

**Independent Test**: Record an event that references a known commit on an approved provider and confirm that its title, author, PR and diff size appear. Repeat with an unapproved host and confirm that no request is sent.

### Tests for User Story 3 ⚠️

- [X] T083 [P] [US3] Tests with local servers in `impl/enrichment/client_test.go`: every blocked address range including IPv6 forms, changing DNS answers, the allow list, redirects to another destination, the response size limit, the timeout, and each token reaching only its own scheme, host and port
- [X] T084 [P] [US3] Integration tests in `itest/enrichment_test.go`: an unapproved host receives no request, three GitLab instances each use their own token, the cache is not shared between sources, results arriving after a stop are discarded, and a provider error reaches readers only as a reason and status

### Backend for User Story 3

- [X] T085 [US3] Implement the restricted HTTP client in `impl/enrichment/client.go` with the address check in the dialer's `Control` hook, and a check by Grafana itself when an HTTP proxy is used (R14, FR-051 to FR-053, FR-057)
- [X] T086 [P] [US3] Implement the commit and pull request calls in `impl/enrichment/github.go`, with `api.github.com` as the only built-in API host that differs, and tests in `impl/enrichment/github_test.go`
- [X] T087 [P] [US3] Implement the commit and merge request calls in `impl/enrichment/gitlab.go`, with tests in `impl/enrichment/gitlab_test.go`
- [X] T088 [US3] Accept `providers` in `impl/sources.go`, normalising and validating `change_source_provider.scheme`, `change_source_provider.host` and `change_source_provider.port` as defined in data-model.md. Keep `change_source_provider.encrypted_token` when `token` is omitted, and clear it when the address changes or `token` is `null` (FR-005, FR-052, FR-054)
- [X] T089 [US3] Implement the enrichment worker in `impl/enricher.go`, claiming deliveries by `change_delivery.enrich_state` and using `change_enrichment.cache_key` and `change_enrichment.fetched_at` for the 24-hour cache. Write results to `change_event.commits` under the stop fence, and at most 2 KB of a failed reply to `change_delivery.provider_excerpts`, all as defined in data-model.md. Respect `enrichment_enabled` (FR-050, FR-055 to FR-057)
- [X] T090 [P] [US3] Add the enrichment requests counter to `impl/metrics.go` and cache removal to `impl/cleanup.go`

### Frontend for User Story 3

- [X] T091 [US3] Add the providers section, with write-only tokens and the warnings about `http` and about who can see commit details, in `fe/admin/ProvidersField.tsx`, with tests in `fe/admin/ProvidersField.test.tsx`
- [X] T092 [P] [US3] Show commit title, author, PR and diff size, pending state and readable failure reasons in `fe/annotation/ChangeEventTooltip.tsx` and `fe/drawer/ChangeEventDetail.tsx`, with tests beside each

**Checkpoint**: Quickstart scenario 3 passes

---

## Phase 8: User Story 6 - Use several tools with one source (Priority: P2)

**Goal**: GitHub Actions and Argo CD deliver to the same source, with the same labels and one timeline.

**Independent Test**: Enable Argo CD on a GitHub source, send one delivery from each tool, and confirm that both land on the source. Send an Argo CD body to the ordinary URL and confirm that it is rejected.

### Tests for User Story 6 ⚠️

- [X] T093 [P] [US6] Integration tests in `itest/argocd_test.go`: the Argo CD contract tests in `ingest.md`, including refusal on the ordinary URL for every source type, refusal of a GitHub delivery on the private URL, rotation and revocation, the disabled setting, and the credential being absent from captured logs, spans, metrics and errors, with and without a sub-path

### Backend for User Story 6

- [X] T094 [P] [US6] Implement the Argo CD parser in `impl/formats/argocd.go` with payloads in `impl/formats/testdata/` and the mapping and identity rules from contract `ingest.md` and R11, and tests in `impl/formats/argocd_test.go`. `on-sync-succeeded` maps to `custom`
- [X] T095 [US6] Add the route `/api/change-events/ingest/:uid/argocd` to `impl/api_ingest.go`, reading the credential from the request context set by `pkg/middleware/ingest_credential.go`, and accepting only Argo CD deliveries (FR-013)
- [X] T096 [US6] Allow type `argocd` and `argocdEnabled` in `impl/sources.go`, and rotation of the `argocd` credential in `impl/api_sources.go`. Follow `change_source.argocd_enabled` and `change_source_credential.kind` in data-model.md: turning it off deletes the `argocd` rows, and turning it on creates a new credential. Return `argocdIngestUrl` only in the one-time responses

### Frontend for User Story 6

- [X] T097 [US6] Add **Accept deliveries from Argo CD**, with its private URL shown once, the warnings, and rotation, to `fe/admin/ChangeSourceForm.tsx`. Add setup steps for all four notifications to `fe/admin/SetupInstructions.tsx`, with tests in `fe/admin/ChangeSourceForm.test.tsx`

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Feed many orgs from one source (Priority: P3)

**Goal**: One source also posts into other orgs, but only where the person adding them may manage sources.

**Independent Test**: As a user who manages sources in A and B but is only a Viewer in C, add B successfully and confirm that C is refused, both in the form and by direct API request.

### Tests for User Story 7 ⚠️

- [X] T098 [P] [US7] Integration tests in `itest/target_orgs_test.go`: every write route as Viewer, Editor, non-member and service account of the target org; B and C together changing nothing; re-adding an org that removed the source; turning on or lengthening quiet; unrelated edits; events continuing after the user who set it up is deleted; and test events staying in the owning org (SC-008)

### Backend for User Story 7

- [X] T099 [US7] Implement the cross-org check in `pkg/services/changeevents/accesscontrol.go` with `ResolveIdentity`, requiring that the resolved identity has exactly the requested org ID and refusing service accounts, with tests in `pkg/services/changeevents/accesscontrol_test.go` (R13)
- [X] T100 [US7] Implement target links in `impl/targets.go` and accept `targetOrgIds` in `impl/sources.go`, with `change_source_target.state` as defined in data-model.md. Run the check before anything is saved, for added orgs and for quiet changes. Removing an org closes its windows in the same transaction (FR-040 to FR-044)
- [X] T101 [US7] Return all active target orgs from the function that `impl/worker.go` uses, except for test events. Read them after the stop fence, and skip and remove deleted orgs. Never write raw deliveries or excerpts to receiving orgs (FR-032, FR-041)
- [X] T102 [US7] Expose `target-orgs`, `incoming` and `DELETE incoming/:uid` in `impl/api_sources.go`, with `target-add` and `target-remove` audit entries, and run `make swagger-gen`. Stopping an incoming source sets the link to `removed`, closes that org's windows, and takes the source's row lock, so nothing is written to that org afterwards (FR-045)
- [X] T103 [P] [US7] Remove links to deleted orgs in `impl/cleanup.go`, with a test in `impl/cleanup_test.go`

### Frontend for User Story 7

- [X] T104 [US7] Add the **Also post to** picker, listing only permitted orgs and marking orgs that removed the source, in `fe/admin/TargetOrgsField.tsx`, with tests in `fe/admin/TargetOrgsField.test.tsx`
- [X] T105 [P] [US7] Add the **From other organizations** tab with a stop action in `fe/admin/IncomingSourcesTab.tsx`, with tests in `fe/admin/IncomingSourcesTab.test.tsx`

**Checkpoint**: Quickstart scenario 7 passes

---

## Phase 10: User Story 8 - Troubleshoot a delivery (Priority: P3)

**Goal**: Dana can see exactly what Grafana received and send it again. Mei cannot.

**Independent Test**: Open the same event as Dana and as Mei. Confirm that only Dana gets the raw delivery and command, and that running the command with the secret re-sends the delivery.

### Tests for User Story 8 ⚠️

- [X] T106 [P] [US8] Tests in `impl/curl_test.go` that run the generated command in `sh` and `bash` against a local server for each format, with bodies containing `'`, `$(...)`, backticks, newlines and 1 MB of data. The server must receive the exact bytes, and nothing may be executed
- [X] T107 [P] [US8] Integration tests in `itest/deliveries_test.go`: `403` for a Viewer, `404` from a receiving org and after 30 days, `base64` for invalid UTF-8, and no credential in the response

### Backend for User Story 8

- [X] T108 [US8] Implement the command builder in `impl/curl.go` as in R16, with `$CHANGE_SOURCE_SECRET` or `$ARGOCD_INGEST_CREDENTIAL` as the placeholder (FR-033)
- [X] T109 [US8] Expose `GET /api/change-sources/:uid/deliveries/:eventUid` in `impl/api_sources.go` with the shape in contract `change-sources-api.md`, and run `make swagger-gen`. It is limited to the owning org (FR-032)

### Frontend for User Story 8

- [X] T110 [US8] Add **View raw delivery**, provider reply excerpts and **Copy as curl** in `fe/drawer/RawDelivery.tsx`, shown only when `canViewDelivery` is true, with tests in `fe/drawer/RawDelivery.test.tsx`

**Checkpoint**: Quickstart scenario 8 passes

---

## Phase 11: User Story 9 - Manage sources as code (Priority: P3)

**Goal**: Sam provisions sources from files for every org.

**Independent Test**: Provision a source from a file, restart, and confirm that it accepts deliveries and is shown as provisioned.

### Tests for User Story 9 ⚠️

- [X] T111 [P] [US9] Tests in `pkg/services/provisioning/changesources/config_reader_test.go` and `provisioner_test.go`, with files in `testdata/`: valid files, `$__env` and `$__file` values, a missing or short secret, an invalid file beside a valid one, a source becoming invalid, `deleteChangeSources`, a changed secret with and without `revokePreviousSecret`, an unchanged file causing no rotation, and an org that removed the source staying removed

### Backend for User Story 9

- [X] T112 [US9] Implement the reader and provisioner in `pkg/services/provisioning/changesources/`, following contract `configuration.md` and R19. Errors name the file and source but never a secret. One invalid source must not stop the others or startup
- [X] T113 [US9] Call the provisioner from `pkg/services/provisioning/provisioning.go`, update `provisioning_mock.go` and `stubs.go`, and run `make gen-go`. It does nothing while the toggle is off
- [X] T114 [US9] Set `change_source.provisioned_from` as defined in data-model.md, and refuse changes to such sources with `403` in `impl/sources.go`, except test and removal by a receiving org. Cover this in `itest/provisioning_test.go`
- [X] T115 [US9] Add the reload endpoint and the scope `provisioners:change-sources` to `pkg/api/admin_provisioning.go`, `pkg/api/accesscontrol.go` and `pkg/api/api.go`, with a test in `pkg/api/admin_provisioning_test.go`
- [X] T116 [P] [US9] Add a commented sample to `conf/provisioning/change-sources/sample.yaml`

### Frontend for User Story 9

- [X] T117 [US9] Show the provisioned badge and a read-only form in `fe/admin/ChangeSourcesPage.tsx` and `fe/admin/ChangeSourceForm.tsx`, with tests beside each

**Checkpoint**: Quickstart scenario 9 passes. The API is stable, so work on the Terraform provider can continue in its own repository (it can start after US4)

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Documentation and checks across all stories

- [X] T118 [P] Write the setup guide per tool (GitHub, GitLab, Argo CD, Generic), quiet during deploys, target orgs, incident response for a leaked secret, and known limitations from plan.md and research.md in `docs/sources/administration/change-events/index.md`. Read `docs/AGENTS.md` first. Say that proxies log the Argo CD URL, and that source managers can silence alerts without silence permissions
- [X] T119 [P] Write the guide for replacing hand-built CI steps in `docs/sources/administration/change-events/migrate-from-annotations/index.md` (FR-064)
- [X] T120 [P] Document the sources, events and ingest APIs in `docs/sources/developer-resources/api-reference/http-api/api-legacy/change_events.md`, and the reload endpoint in `admin.md` beside it
- [X] T121 [P] Document the settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, provisioning in `docs/sources/administration/provisioning/index.md`, and the actions, scope and fixed roles under `docs/sources/administration/roles-and-permissions/access-control/`
- [X] T122 [P] Describe the Changes annotation and drawer in `docs/sources/visualizations/dashboards/build-dashboards/annotate-visualizations/index.md`
- [X] T123 Add an end-to-end secret search in `itest/secrets_test.go`: run every route and all four formats with known secret values, then search responses, logs, spans, metrics and annotation rows for them (FR-014, SC-005)
- [X] T124 [P] Add tests for the toggle being turned off at run time in `itest/toggle_test.go`: `404` on all routes, no new writes, and open silences ending at their set time
- [X] T125 [P] Run the existing annotation, public dashboard, alerting silence and provisioning tests with the toggle on and off, starting with `pkg/services/annotations/` and `pkg/tests/api/annotations/`, and fix any difference (FR-064)
- [X] T126 Do a security review of ingest, outgoing requests, permissions across orgs and rendering in `pkg/services/changeevents/` and `public/app/features/change-events/`, and fix the findings
- [ ] T127 Run the load check in `specs/001-change-events/quickstart.md` on PostgreSQL and record the results in the PR. Fix whatever misses SC-002
  - **Open: the response time target could not be confirmed.** On PostgreSQL, 15,000 deliveries at 50 per second for 5 minutes were all accepted and all processed within 5 seconds, which meets the delay target. The 99th percentile of the `202` response was 1,618 ms (median 20 ms), over the 150 ms target. Later 1-minute runs gave 184 ms to 5,687 ms. The test machine was overloaded by other work (load average 280 to 900 on 192 cores), and a request that does only one lookup had a 99th percentile of 258 ms to 8,923 ms in the same minutes. Repeat the check on an idle machine before enabling the toggle widely.
- [X] T128 Run every automated check and all ten scenarios in `specs/001-change-events/quickstart.md`, including the integration tests on MySQL and PostgreSQL

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (1) → Foundational (2) → US1 (3) ─┬→ US2 (4) ─┬→ US5 (6)   also needs US4
                                        │           ├→ US3 (7)
                                        │           └→ US8 (10)
                                        ├→ US4 (5)
                                        ├→ US6 (8)
                                        ├→ US7 (9)   quiet checks also need US5
                                        └→ US9 (11)  covers fields of US3, US5, US6, US7
All wanted stories → Polish (12)
```

### User Story Dependencies

| Story | Needs | Why |
| --- | --- | --- |
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Events to show. Its backend can be built against rows inserted by tests |
| US4 (P2) | US1; the cleanup job T050 | Extends sources and cleanup |
| US5 (P2) | US1, US2, US4 | Silence links open the event page, and plan.md requires the off switch first |
| US3 (P2) | US1, US2 | Shown in the tooltip and drawer |
| US6 (P2) | US1; T066 for immediate revocation | – |
| US7 (P3) | US1, US5 | Quiet needs permission in every target org |
| US8 (P3) | US1, US2 | Opened from the event detail. The Argo CD command needs US6, provider excerpts need US3 |
| US9 (P3) | US1, US4 | Deleted sources go to Recently deleted. Fields of a story that is not complete are refused, as in the API |

### Within Each Story

- Tests first, then store and domain logic, then API, then frontend
- The backend PR merges before the frontend PR that uses it
- Tasks that edit `impl/sources.go`, `impl/api_sources.go`, `impl/worker.go`, `impl/cleanup.go`, `impl/metrics.go` or `fe/admin/ChangeSourceForm.tsx` must not run at the same time as another task on the same file, also across stories

### Gates

- T010: human sign-off on the migration before it merges
- T046: merged before the toggle is enabled outside the team
- T071: done before the reconciler, T077
- Every `git push` needs explicit human approval (`AGENTS.md`)

---

## Parallel Examples

```text
Foundational, after T010:  T011, T012, T013, T014, T015, T018
US1 tests:                T021, T022, T023, T024
US1 backend:              T027, T028, T029, T034, T035
US2 tests:                T043, T044
US2 backend:              T047, T051
US2 frontend:             T054, T056, T062; then T059 and T060 after the drawer
US4:                      T069 and T070, once the backend is merged
US5:                      T072, T073; later T081 and T082
US3:                      T083, T084; then T086 and T087; later T091 and T092
US6:                      T093, T094
US7:                      T098 with T099; later T104 and T105
US8:                      T106, T107
US9:                      T111, T116
Polish:                   T118 to T122, T124, T125
```

After US1, one person can take US2 while another takes US4. After US5, US3, US6 and US7 can run in parallel if edits to the shared files above are coordinated.

---

## Implementation Strategy

### Minimum viable product: US1 and US2

US1 alone records changes but has no view of them, so the MVP is both P1 stories, as in spec.md and plan.md.

1. Complete Setup and Foundational, and get the migration reviewed.
2. Complete US1 and validate quickstart scenario 1.
3. Complete US2 and validate quickstart scenario 2, including the public dashboard and snapshot checks.
4. Stop and validate with the team before going further.

### Incremental delivery

1. US4: safe to connect real tools in production.
2. US5: quiet during deploys, for one org.
3. US3 and US6: commit context and Argo CD.
4. US7, US8 and US9: many orgs, troubleshooting, and files.
5. Polish, then public preview.

---

## Notes

- Each frontend PR runs `make i18n-extract`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write`. Each backend PR runs `make lint-go`, and `make gen-go` when wiring changed.
- Use `testing/synctest` instead of sleeps. Tests that need the database matrix are named `TestIntegration*`.
- Not covered by tasks: the Terraform provider (separate repository), turning the toggle on by default in 14.0, and the product outcomes SC-009 to SC-011, which can only be measured after release.
- If a task contradicts data-model.md or a contract, the design document wins.

---

description: "Task list for Change Events"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for new functionality and plan.md has a Testing section. Go tests use `testing/synctest` instead of sleeps. Tests that need the database matrix are named `TestIntegration*`.

**Organization**: Tasks are grouped by user story. Within a story, backend tasks come before frontend tasks because the two must ship in separate PRs.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks once any tasks named in "depends on" are done (different files)
- **[Story]**: The user story the task belongs to (US1 to US8)
- "data-model.md `table.column`" cites the canonical definition of that field. Limits and allowed values are defined there and not repeated here.

## Path Conventions

- `CE` is short for `pkg/services/changeevents`, and `IMPL` for `pkg/services/changeevents/changeeventsimpl`.
- `FE` is short for `public/app/features/change-events`.
- Go tests sit beside the code they test. All other paths are relative to the repository root.

## Decisions made while generating tasks

Nobody was available to confirm these. Each can be changed without reordering the work.

1. **Argo CD acceptance is in US5; refusal is in US1.** US1 recognises Argo CD-shaped deliveries and always refuses them, so signing cannot be bypassed in the MVP. Type `argocd` cannot be created until US5.
2. **The restricted delivery endpoint is in US7**, although plan.md lists it in delivery step 2. Until then `canViewDelivery` is always `false`, and the body is stored but cannot be read.
3. **Page URLs**: `/admin/change-sources` for sources and `/change-events/{eventUID}` for the event page. The design documents do not name them.
4. **Silence comment without a deployment ID**: the event UID takes the place of the deployment ID in the FR-041 text.
5. **Window closing is built in US4.** US2 increases `generation`, which already discards queued work. US4 adds closing windows to the same transactions, so no window can exist before the code that closes it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings and package skeleton

- [X] T001 Register `changeEvents` in `pkg/services/featuremgmt/registry.go` with `Generate{LegacyGo: true, React: true}` and `Expression: "false"` (research.md R16), then run `make gen-feature-toggles`
- [X] T002 [P] Parse the `[change_events]` section into a typed struct on `setting.Cfg` in `pkg/setting/setting_change_events.go`, with tests for defaults, invalid values, and host, IP and CIDR entries in `pkg/setting/setting_change_events_test.go` (contracts/configuration.md)
- [X] T003 [P] Add the `[change_events]` section to `conf/defaults.ini` and `conf/sample.ini` with the text in contracts/configuration.md
- [X] T004 [P] Create the service interface, domain types and errutil errors in `CE/changeevents.go`, `CE/models.go` and `CE/errors.go`. Include every `changeEvents.*` error ID in contracts/management-api.md, and the narrow silence and annotation interfaces described in plan.md
- [X] T005 [P] Add owners for `pkg/services/changeevents/`, `pkg/services/provisioning/changesources/`, `pkg/tests/api/changeevents/` and `public/app/features/change-events/` to `.github/CODEOWNERS`, using the team that owns `pkg/services/annotations/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, leak prevention, permissions and service wiring

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Path redaction and the public dashboard exclusion must merge before any code that accepts deliveries.

### Schema

- [X] T006 Create the source tables in `pkg/services/sqlstore/migrations/change_events_mig.go` and call the migration at the end of `pkg/services/sqlstore/migrations/migrations.go`. It must run whether or not the toggle is on. Columns, types, unique keys and indexes follow data-model.md for each of:
  - data-model.md `change_source.id`, `change_source.uid`, `change_source.org_id`, `change_source.name`, `change_source.type`, `change_source.enabled`, `change_source.emergency_off`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.linked_folders`, `change_source.argocd_enabled`, `change_source.enrichment_enabled`, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`, `change_source.generation`, `change_source.version`, `change_source.provisioned_from`, `change_source.provisioned_orgs`, `change_source.deleted_at`, `change_source.delete_reason`, `change_source.created`, `change_source.updated`, `change_source.created_by`, `change_source.updated_by`
  - data-model.md `change_source_secret.id`, `change_source_secret.source_uid`, `change_source_secret.kind`, `change_source_secret.slot`, `change_source_secret.value`, `change_source_secret.expires_at`, `change_source_secret.created`
  - data-model.md `change_source_host.id`, `change_source_host.source_uid`, `change_source_host.provider`, `change_source_host.scheme`, `change_source_host.host`, `change_source_host.port`, `change_source_host.token`
  - data-model.md `change_source_org.id`, `change_source_org.source_uid`, `change_source_org.org_id`, `change_source_org.state`, `change_source_org.added_by`, `change_source_org.updated`
- [X] T007 Add the delivery and event tables to `pkg/services/sqlstore/migrations/change_events_mig.go`, following data-model.md for each of:
  - data-model.md `change_delivery.id`, `change_delivery.event_uid`, `change_delivery.source_uid`, `change_delivery.generation`, `change_delivery.format`, `change_delivery.dedupe_hash`, `change_delivery.normalized`, `change_delivery.body`, `change_delivery.enrich_status`, `change_delivery.enrich_detail`, `change_delivery.is_test`, `change_delivery.received_at`
  - data-model.md `change_delivery_task.id`, `change_delivery_task.delivery_id`, `change_delivery_task.org_id`, `change_delivery_task.kind`, `change_delivery_task.status`, `change_delivery_task.attempts`, `change_delivery_task.next_run_at`, `change_delivery_task.lease_owner`, `change_delivery_task.lease_until`
  - data-model.md `change_event.id`, `change_event.event_uid`, `change_event.org_id`, `change_event.annotation_id`, `change_event.annotation_updated`, `change_event.source_uid`, `change_event.source_name`, `change_event.source_org_id`, `change_event.event_key_hash`, `change_event.kind`, `change_event.time`, `change_event.received_at`, `change_event.message`, `change_event.author`, `change_event.deployment_id`, `change_event.labels`, `change_event.labels_dropped`, `change_event.service_hash`, `change_event.env_hash`, `change_event.repository`, `change_event.commits`, `change_event.links`, `change_event.quiet_status`, `change_event.search_text`, `change_event.is_test`
- [X] T008 Add the enrichment, window and cache tables to `pkg/services/sqlstore/migrations/change_events_mig.go`, following data-model.md for each of:
  - data-model.md `change_enrichment.event_uid`, `change_enrichment.status`, `change_enrichment.failure_category`, `change_enrichment.commits`, `change_enrichment.search_text`
  - data-model.md `change_deploy_window.id`, `change_deploy_window.org_id`, `change_deploy_window.source_uid`, `change_deploy_window.deployment_hash`, `change_deploy_window.deployment_id`, `change_deploy_window.event_uid`, `change_deploy_window.labels`, `change_deploy_window.desired`, `change_deploy_window.status`, `change_deploy_window.close_reason`, `change_deploy_window.opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.quiet_ms`, `change_deploy_window.last_finish_time`, `change_deploy_window.silence_id`, `change_deploy_window.silence_starts_at`, `change_deploy_window.silence_ends_at`, `change_deploy_window.version`, `change_deploy_window.lease_until`, `change_deploy_window.next_run_at`, `change_deploy_window.last_error`
  - data-model.md `change_commit_cache.source_uid`, `change_commit_cache.host`, `change_commit_cache.repository`, `change_commit_cache.sha`, `change_commit_cache.result`, `change_commit_cache.expires_at`
- [X] T009 Add `TestIntegrationChangeEventsMigration` in `pkg/services/sqlstore/migrations/change_events_mig_test.go`. Check that every unique key rejects duplicates, and that a source name can be reused once the earlier source is deleted (depends on T006, T007, T008)

### Leak prevention in shared code

- [X] T010 [P] Add a redaction helper in `pkg/middleware/redact_path.go` with table tests in `pkg/middleware/redact_path_test.go`: sub-path prefix, percent-encoded variants, trailing segments and unrelated paths (research.md R6)
- [X] T011 Use the helper in `pkg/middleware/request_tracing.go`, `pkg/middleware/gziper.go`, `pkg/middleware/loggermw/logger.go`, and the "chain did not write HTTP response" error in `pkg/web/context.go`, which research.md R6 does not list. If an import cycle results, move the helper to a leaf package. Extend the existing tests to search spans and logs for a planted credential, and check that other paths are unchanged (depends on T010)
- [X] T012 Add `OnlyChangeEvents` and `ExcludeChangeEvents` (`json:"-"`) to `ItemQuery` in `pkg/services/annotations/models.go` and apply them in SQL in `pkg/services/annotations/annotationsimpl/xorm_store.go`, so that `LIMIT` stays correct. Add integration tests in `pkg/services/annotations/annotationsimpl/xorm_store_test.go` (depends on T007)
- [X] T013 Keep change events in the legacy store and merge them on read in the `proxy-all` phase in `pkg/services/annotations/annotationsapi/migration_repository.go`, covering `search` and `legacyTagsToMerge`, with tests in `migration_repository_test.go` (research.md R3; depends on T012)
- [X] T014 [P] Exclude rows referenced by `change_event` in `pkg/registry/apps/annotation/migrator/reader_mysql.go`, with tests in `reader_mysql_test.go` (depends on T007)
- [X] T015 [P] Skip `changes` queries and set `ExcludeChangeEvents` on all others in `FindAnnotations` in `pkg/services/publicdashboards/internal/service/query.go`. Test in `query_annotations_test.go` that an ordinary annotation query for the tag `change` returns no change events (FR-029; depends on T012)

### Service skeleton

- [X] T016 [P] Define `changesources:read` and `changesources:write`, the fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` granted to Admin, and the page access evaluator in `CE/accesscontrol.go` (FR-057; research.md R10; depends on T004)
- [X] T017 Create the Wire provider, role and route registration, a per-request toggle check with OpenFeature, and an empty `Run` loop in `IMPL/service.go`. Every route returns `404` when the toggle is off (depends on T001, T002, T004, T016)
- [X] T018 Add the provider to `pkg/server/bootstrap/wire/sets.go` and `pkg/server/wire_core.go`, and the service to `pkg/registry/backgroundsvcs/background_services.go`, then run `make gen-go` (depends on T017)
- [X] T019 [P] Add fakes for the service, silence and annotation interfaces in `CE/fakes/fakes.go` (depends on T004)
- [X] T020 [P] Register the page routes `/admin/change-sources`, `/admin/change-sources/*` and `/change-events/:uid` in `pkg/api/api.go`, and a navigation entry visible with `changesources:read` when the toggle is on in `pkg/services/navtree/navtreeimpl/admin.go` (depends on T001, T016)

**Checkpoint**: Grafana starts with the toggle on or off, all tables exist, and no credential or change event can leak through shared code

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes on a dashboard (Priority: P1) 🎯 MVP

**Goal**: Create a source, receive signed GitHub, GitLab and Generic deliveries, and show markers on dashboards.

**Independent Test**: Create a GitHub source, send a correctly signed deployment delivery, and check that a marker appears for a Viewer on a dashboard whose `$service` matches (quickstart.md sections 1 and 2).

### Backend tests for User Story 1

> Write these first and confirm that they fail before the implementation.

- [X] T021 [P] [US1] Add sample GitHub, GitLab and Generic payloads in `IMPL/formats/testdata/`, and tests in `IMPL/formats/formats_test.go` for recognition order, signature checks, every GitHub, GitLab and Generic row of the mapping table in contracts/ingest-api.md, and refusal of Argo CD-shaped bodies with a valid Generic signature
- [X] T022 [P] [US1] Add tests in `IMPL/formats/labels_test.go` for each row of "Label and content rules" in data-model.md, default and delivery overlay, and empty and reserved labels
- [X] T023 [P] [US1] Add contract tests in `pkg/tests/api/changeevents/ingest_test.go` for each status in contracts/ingest-api.md reachable in this story, identical `401` bodies, no source details in responses, and a flood of unauthenticated requests that leaves the source's allowance intact (FR-016)
- [X] T024 [P] [US1] Add contract tests in `pkg/tests/api/changeevents/sources_test.go` for list, create, get, update and test event: permissions, show-once credentials with `no-store`, `name-exists`, `version-conflict`, `source-limit-reached` and `link-forbidden`
- [X] T025 [P] [US1] Add contract tests in `pkg/tests/api/changeevents/events_test.go` for filters, cursor paging and one test per read route for a Viewer, a user in another org and a user without annotation permission. Check that no response contains the raw body, that a hand-made annotation with the same tags never appears as a change event, and that `/api/annotations?tags=change` returns events without `data` (FR-026, FR-028, FR-031, FR-033)
- [X] T026 [P] [US1] Add `TestIntegration*` tests in `IMPL/publish_test.go` and `IMPL/worker_test.go`: atomic publish, competing workers, crash and retry at each step without duplicates, a failing org not blocking another, and tasks surviving a restart (FR-019)

### Backend implementation for User Story 1

- [X] T027 [P] [US1] Implement credential generation, encryption and lookup in `IMPL/secrets.go`, outside any transaction (research.md R11), following data-model.md `change_source_secret.kind`, `change_source_secret.slot`, `change_source_secret.value` and `change_source_secret.expires_at`
- [X] T028 [P] [US1] Register data-model.md `change_source_secret.value` and `change_source_host.token` for re-encryption in `pkg/services/secrets/migrator/migrator.go`, with a key rotation test covering both columns
- [X] T029 [P] [US1] Implement source queries in `IMPL/store_sources.go`. Check the source limit in the insert transaction and use optimistic concurrency, per data-model.md `change_source.name`, `change_source.deleted_at` and `change_source.version`. Never cache source state (SC-003)
- [X] T030 [US1] Implement create, get, list and update in `IMPL/sources.go`. Validate data-model.md `change_source.name`, `change_source.type`, `change_source.default_labels`, `change_source.linked_dashboards` and `change_source.linked_folders`. Task-specific narrowing: refuse type `argocd` until US5. Check edit permission only for links the request adds (FR-008; depends on T027, T029)
- [X] T031 [US1] Implement the list, create, get and update routes with swagger annotations in `CE/api_sources.go`, returning the source shape in contracts/management-api.md (depends on T030)
- [X] T032 [P] [US1] Implement recognition and the shared format interface in `IMPL/formats/formats.go`. Argo CD-shaped deliveries are recognised and always refused in this story (FR-010, research.md R5)
- [X] T033 [P] [US1] Implement label merging and content limits in `IMPL/formats/labels.go`, following data-model.md `change_event.labels`, `change_event.labels_dropped`, `change_event.message`, `change_event.author`, `change_event.links`, `change_event.commits`, `change_event.deployment_id` and data-model.md "Label and content rules"
- [X] T034 [P] [US1] Implement GitHub authentication and mapping in `IMPL/formats/github.go`, including the event key that merges `deployment` with `deployment_status: in_progress` (depends on T032, T033)
- [X] T035 [P] [US1] Implement GitLab authentication and mapping in `IMPL/formats/gitlab.go` (depends on T032, T033)
- [X] T036 [P] [US1] Implement Generic authentication, timestamp check, optional `id` and mapping in `IMPL/formats/generic.go`, accepting only the kinds in data-model.md `change_event.kind` (depends on T032, T033)
- [X] T037 [P] [US1] Implement the per-source bucket, the failure bucket keyed by source and client address, and the shared concurrency limit in `IMPL/ratelimit.go`. Bound the memory used, and test with `testing/synctest` in `IMPL/ratelimit_test.go` (research.md R13)
- [X] T038 [P] [US1] Implement storing a delivery with its tasks in one transaction, duplicate detection and task claiming in `IMPL/store_deliveries.go`, following data-model.md `change_delivery.dedupe_hash`, `change_delivery.normalized`, `change_delivery.body`, `change_delivery_task.kind`, `change_delivery_task.status`, `change_delivery_task.attempts` and `change_delivery_task.lease_until`. No method used by timeline reads may select a restricted column
- [X] T039 [P] [US1] Define `deliveries_total`, `processing_delay_seconds` and `tasks_failed_total` once with `promauto.With(reg)` in `IMPL/metrics.go`, with the label values in contracts/configuration.md
- [X] T040 [US1] Implement the single receive path in `IMPL/receive.go`, in the check order of contracts/ingest-api.md: read limit, authentication against current and unexpired previous credentials without early return, duplicate and event-key checks, one `publish` task per receiving org, one log line and metrics per delivery (depends on T034, T035, T036, T037, T038, T039, T027, T029)
- [X] T041 [US1] Implement `POST /api/change-events/ingest/{sourceUID}` without a Grafana session in `CE/api_ingest.go`, with the responses and `Retry-After` in contracts/ingest-api.md (depends on T040)
- [X] T042 [P] [US1] Implement event insert, merge and timeline queries in `IMPL/store_events.go`. Inner-join `annotation`, page by `(time, id)`, always match events with no service or env label, and escape `LIKE` wildcards. Follow data-model.md `change_event.event_key_hash`, `change_event.service_hash`, `change_event.env_hash`, `change_event.search_text` and `change_event.annotation_updated`
- [X] T043 [US1] Implement transactional publish in `IMPL/publish.go`: check source state, generation and org membership again, then write the event and its organization annotation. Annotation text is HTML-escaped and `data` is not set. Write tags in the priority order of research.md R2 so that `tags_length` never drops a filtering tag (depends on T042, T038)
- [X] T044 [US1] Implement task workers with leases, backoff, a local wake signal and a 1-second poll in `IMPL/worker.go`, and start them from `IMPL/service.go`. They stop publishing when the toggle is off (depends on T043)
- [X] T045 [US1] Implement the timeline, single event and linked dashboard routes with swagger annotations in `CE/api_events.go`. Take permissions, limits and response shape from contracts/timeline-api.md (depends on T042)
- [X] T046 [US1] Implement **Send test event** in `IMPL/sources.go` and its route in `CE/api_sources.go`. It goes through `IMPL/receive.go`, is written to the owning org only, and is the only writer of data-model.md `change_delivery.is_test` and `change_event.is_test` (FR-007; depends on T040, T031)
- [X] T047 [US1] Emit audit entries for create, update and test event in `IMPL/audit.go`, without secrets. Check whether enterprise supplies a logger for `/api` requests and record the answer in `specs/001-change-events/research.md` R18 (depends on T030, T046)
- [X] T048 [US1] Run `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` and confirm that all routes in this story appear in the merged spec (depends on T031, T041, T045, T046)

### Frontend for User Story 1

- [X] T049 [US1] Regenerate the RTK Query clients with `pnpm --filter @grafana/api-clients generate-apis`, then add typed wrappers with cache tags in `FE/api/changeEventsApi.ts` (depends on T048)
- [X] T050 [P] [US1] Add selectors for the source pages and the Changes annotation to `packages/grafana-e2e-selectors/src/selectors/pages.ts` and `components.ts`
- [X] T051 [P] [US1] Implement marker text and `http`/`https` URL checks in `FE/utils/markerText.ts` and `FE/utils/safeUrl.ts`, with tests that use hostile strings
- [X] T052 [P] [US1] Build the source list in `FE/sources/SourceListPage.tsx`, with component tests (depends on T049)
- [X] T053 [US1] Build the create and edit form in `FE/sources/SourceForm.tsx`, with component tests: name, type, default labels, linked dashboards and folders, the notice about who can see events (FR-029), and version conflict handling (depends on T049)
- [X] T054 [US1] Build setup instructions in `FE/sources/SetupInstructions.tsx` for GitHub, GitLab and Generic: ingest URL, show-once secret and **Send test event**. Secrets must never enter the Redux store or the URL (depends on T053)
- [X] T055 [US1] Register lazy-loaded source routes behind the toggle in `public/app/routes/routes.tsx` (depends on T052, T053)
- [X] T056 [P] [US1] Add `GrafanaAnnotationType.Changes` to `public/app/plugins/datasource/grafana/types.ts`, its query to `datasource.ts` and its editor option to `components/AnnotationQueryEditor.tsx`, with tests for missing variables, "All", several values and batches of 100 (research.md R15; depends on T049, T051)
- [X] T057 [US1] Add the disabled Changes layer to new dashboards in `public/app/features/dashboard-scene/serialization/buildNewDashboardSaveModel.ts`. Put the rule that enables it when a `service` variable exists or is added before the first save in `FE/dashboard/changesLayerDefaults.ts`. Never set `builtIn`. Update default dashboard snapshots, and check that nothing changes when the toggle is off (depends on T056)
- [X] T058 [US1] Add the layer at runtime on linked dashboards in `FE/dashboard/automaticChangesLayer.ts`. Exclude it from `transformSceneToSaveModel.ts`, `transformSceneToSaveModelSchemaV2.ts` and `DashboardSceneChangeTracker.ts` under `public/app/features/dashboard-scene/`, with tests that viewing never makes a dashboard dirty (depends on T056)
- [X] T059 [US1] Leave Changes layer data out of dashboard snapshots in `public/app/features/dashboard-scene/serialization/transformSceneToSaveModel.ts`, with a test that no event text is present (FR-028; depends on T058)
- [X] T060 [US1] Add `e2e-playwright/various-suite/change-events.spec.ts`: create a source, send a signed delivery and see its marker on a dashboard (depends on T055, T054, T057)

**Checkpoint**: User Story 1 works on its own. Release it to users only together with User Story 2

---

## Phase 4: User Story 2 - Turn off, rotate, delete and restore a source (Priority: P1)

**Goal**: A source can be cut off immediately, its credentials rotated, and an accidental deletion undone.

**Independent Test**: Delete an active source, send a valid delivery and confirm that nothing is written. Restore the source and confirm that its settings and history are intact and deliveries work again (quickstart.md section 3).

### Backend tests for User Story 2

- [X] T061 [P] [US2] Add contract tests in `pkg/tests/api/changeevents/lifecycle_test.go` for enable, disable, delete, restore and rotate: `410` on the next delivery, `name-exists` on restore, the refused period, and rotation recommended after a leak
- [X] T062 [P] [US2] Add `TestIntegration*` tests in `IMPL/lifecycle_test.go`: deliveries accepted before a disable, delete, or delete and restore are discarded (FR-015), and earlier events survive
- [X] T063 [P] [US2] Add `testing/synctest` tests in `IMPL/secrets_test.go` for the 24-hour grace period, immediate revocation, and a second rotation that replaces the older previous credential

### Backend implementation for User Story 2

- [X] T064 [US2] Implement enable, disable, delete and restore in `IMPL/sources.go`, following the states in data-model.md for `change_source.enabled`, `change_source.generation`, `change_source.deleted_at` and `change_source.delete_reason`. The state change and the generation increase share one transaction
- [X] T065 [P] [US2] Implement rotation and immediate revocation in `IMPL/secrets.go`, per data-model.md `change_source_secret.slot` and `change_source_secret.expires_at`
- [X] T066 [US2] Add the enabled, delete, restore and rotate routes and `?deleted=true` to `CE/api_sources.go`, with `no-store` on generated credentials. Audit each action in `IMPL/audit.go` (depends on T064, T065)
- [X] T067 [US2] Implement the 10-minute job in `IMPL/cleanup.go` with `serverlock.LockAndExecute`: purge expired sources and their child rows, delete events whose annotation is gone and then their enrichment and bodies, and delete expired credentials, finished tasks and old deliveries (data-model.md "Cleanup"). Start it from `IMPL/service.go`, with integration tests in `IMPL/cleanup_test.go`
- [X] T068 [US2] Register removal of an org's rows with `orgdelete.Registrar` in `IMPL/orgs.go`, with an integration test that a deleted receiving org is skipped and other orgs are unaffected
- [X] T069 [US2] Run `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` (depends on T066)

### Frontend for User Story 2

- [X] T070 [US2] Regenerate the API clients and add lifecycle endpoints to `FE/api/changeEventsApi.ts` (depends on T069)
- [X] T071 [US2] Add enable, disable and delete to `FE/sources/SourceListPage.tsx`, with a confirmation that says deliveries are refused while the source is deleted and offers "secret leaked" as the reason, with tests (FR-056; depends on T070)
- [X] T072 [P] [US2] Build the rotate dialog in `FE/sources/RotateCredentialModal.tsx`, with immediate revocation and show-once values, with tests (depends on T070)
- [X] T073 [P] [US2] Build **Recently deleted** in `FE/sources/RecentlyDeletedPage.tsx`, with tests: ask for a new name on conflict, state the refused period, and recommend rotation after a leak (depends on T070)
- [X] T074 [US2] Link the rotate dialog from `FE/sources/SourceForm.tsx` and add the Recently deleted route to `public/app/routes/routes.tsx` (depends on T072, T073)

**Checkpoint**: User Stories 1 and 2 form the smallest safe release

---

## Phase 5: User Story 3 - Understand a change during an incident (Priority: P2)

**Goal**: Markers carry commit and PR context. A drawer, event page, Explore and the alert rule page show changes.

**Independent Test**: Send a delivery that references a known commit on an approved provider host and check the marker, the drawer, the alert rule page and Explore as a Viewer.

### Backend tests for User Story 3

- [X] T075 [P] [US3] Add tests in `IMPL/enrich/client_test.go` for each rule in research.md R12: DNS rebinding, IPv4 embedded in IPv6, redirects to another origin, metadata addresses, host names in `allowed_internal_hosts` that resolve to loopback, ignored proxy variables, and no token sent to an unapproved destination (SC-006)
- [X] T076 [P] [US3] Add tests in `IMPL/enrich/providers_test.go` with sample GitHub and GitLab responses: failure categories, retries, the 20-commit limit, hostile repository and SHA values, and non-commit revisions
- [X] T077 [P] [US3] Add contract tests in `pkg/tests/api/changeevents/enrichment_test.go`: host tokens are write-only, `token-required`, `insecure-host`, and only the failure category is visible to a Viewer

### Backend implementation for User Story 3

- [X] T078 [US3] Implement provider hosts in `IMPL/hosts.go` and `IMPL/store_sources.go`, and accept them in `IMPL/sources.go` and `CE/api_sources.go`, following data-model.md `change_source_host.provider`, `change_source_host.scheme`, `change_source_host.host`, `change_source_host.port`, `change_source_host.token` and `change_source.enrichment_enabled`
- [X] T079 [P] [US3] Implement the restricted HTTP client in `IMPL/enrich/client.go`: address check in the dialer's `Control` hook, same-origin redirects, a 10-second timeout and no proxy
- [X] T080 [P] [US3] Implement GitHub lookups with validated, path-escaped values in `IMPL/enrich/github.go` (depends on T079)
- [X] T081 [P] [US3] Implement GitLab lookups with validated, path-escaped values in `IMPL/enrich/gitlab.go` (depends on T079)
- [X] T082 [P] [US3] Implement the per-source cache in `IMPL/enrich/cache.go`, successes only, cleared when the source's hosts change, following data-model.md `change_commit_cache.result` and `change_commit_cache.expires_at`
- [X] T083 [US3] Queue one `enrich` task per event in `IMPL/receive.go` and process it in `IMPL/enrichment.go`, outside any transaction. Follow data-model.md `change_enrichment.status`, `change_enrichment.failure_category`, `change_enrichment.commits`, `change_enrichment.search_text`, `change_delivery.enrich_status` and `change_delivery.enrich_detail`. Skip when the instance or source has enrichment off, and check source state again before each request (depends on T078, T080, T081, T082)
- [X] T084 [US3] Implement `annotate` tasks in `IMPL/publish.go`. Update the annotation text unless a user edited it, per data-model.md `change_event.annotation_updated`, and wait until the event is published (depends on T083)
- [X] T085 [US3] Return enrichment in `CE/api_events.go` and search its text in `IMPL/store_events.go`. Add `enrichment_requests_total` to `IMPL/metrics.go` and expired cache rows to `IMPL/cleanup.go` (depends on T083)
- [X] T086 [US3] Run `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` (depends on T078, T085)

### Frontend for User Story 3

- [X] T087 [US3] Regenerate the API clients and extend `FE/api/changeEventsApi.ts` (depends on T086)
- [X] T088 [P] [US3] Build the provider host fields in `FE/sources/EnrichmentFields.tsx` and use them in `FE/sources/SourceForm.tsx`, with tests: ask for the token again when the destination changes, and warn about plain HTTP (FR-049; depends on T087)
- [X] T089 [P] [US3] Build event detail in `FE/events/EventDetail.tsx` with every item in FR-030, rendered as plain text, with tests that use hostile content (depends on T087)
- [X] T090 [US3] Build the filterable timeline with paging in `FE/events/EventTimeline.tsx` and the drawer in `FE/events/ChangesDrawer.tsx`, with tests. Report drawer opens with `reportInteraction`, without labels or content (FR-062; depends on T089)
- [X] T091 [US3] Build the event page in `FE/events/EventPage.tsx` and its route in `public/app/routes/routes.tsx` (depends on T089)
- [X] T092 [P] [US3] Show commit title, PR number, diff size and author in the marker text in `FE/utils/markerText.ts`, using plain text only (depends on T087)
- [X] T093 [US3] Add the drawer button to the dashboard toolbar in `public/app/features/dashboard-scene/scene/new-toolbar/actions/`, `public/app/features/dashboard-scene/sidebar/DashboardSidebarSplitter.tsx` and `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx`, passing the time range and service and env variables, with tests. Read `public/app/features/dashboard-scene/AGENTS.md` first (depends on T090)
- [X] T094 [US3] Add the drawer button to `public/app/features/explore/ExploreToolbar.tsx` and a Changes toggle, off by default, to `public/app/features/explore/Graph/GraphContainer.tsx`, with tests (depends on T090)
- [X] T095 [P] [US3] Show the last 6 hours of changes for the rule's `service` label in `public/app/features/alerting/unified/components/rule-viewer/RecentChanges.tsx`, used by `Details.tsx`, with tests for a missing label and missing permission. Read `public/app/features/alerting/unified/AGENTS.md` first (depends on T087)

**Checkpoint**: A Viewer can answer "what changed?" from a dashboard, Explore or an alert rule

---

## Phase 6: User Story 4 - Keep alerts quiet during a deploy (Priority: P2)

**Goal**: Matching alerts are silenced while a deploy runs and page again afterwards.

**Independent Test**: With the option on, send start and finish events for one deployment while matching and non-matching alerts fire, and check which ones notify (quickstart.md section 4).

### Backend tests for User Story 4

- [X] T096 [P] [US4] Add `testing/synctest` tests in `IMPL/windows_test.go` for every row of the transition table in data-model.md, including finish before start, late starts, no deployment ID, accumulated quiet time across gaps, and a repeated delivery that changes nothing (FR-018)
- [X] T097 [P] [US4] Add tests against a real embedded Alertmanager in `IMPL/reconciler_test.go`: extend with an unchanged start and matchers, manual expiry, expiry racing with an update, adoption after a crash, "not found" during gossip delay, and retries until `ends_at`
- [X] T098 [P] [US4] Add contract tests in `pkg/tests/api/changeevents/quiet_test.go` for `quiet-forbidden` and `alerting-disabled`, exact matching on all labels (SC-008), expiry within 30 seconds of a finish (SC-007), and windows closing on disable, delete and quieting off

### Backend implementation for User Story 4

- [X] T099 [P] [US4] Implement window queries with optimistic concurrency and leases in `IMPL/store_window.go`, following data-model.md `change_deploy_window.deployment_hash`, `change_deploy_window.desired`, `change_deploy_window.status`, `change_deploy_window.close_reason`, `change_deploy_window.version` and `change_deploy_window.lease_until`
- [X] T100 [US4] Implement the transitions as pure functions in `IMPL/windows.go`, following data-model.md `change_deploy_window.opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.quiet_ms` and `change_deploy_window.last_finish_time` (depends on T099)
- [X] T101 [US4] Apply transitions in the publish transaction in `IMPL/publish.go` and store the outcome in data-model.md `change_event.quiet_status`. Merged starts for a known deployment extend the window without adding a marker. Test events and events with data-model.md `change_event.labels_dropped` above zero never open one (depends on T100)
- [X] T102 [P] [US4] Implement the silence adapter over `MultiOrgAlertmanager` in `IMPL/silences.go`: exact matchers on all non-reserved labels, and the FR-041 comment with the event page link. It must work when Grafana Alerting is disabled (depends on T019)
- [X] T103 [US4] Implement the reconciler in `IMPL/reconciler.go` as described in research.md R9, and start it from `IMPL/service.go`. Adopt only active silences whose comment matches exactly. Record failures in data-model.md `change_deploy_window.last_error`. When the toggle is off it only closes windows (depends on T099, T102)
- [X] T104 [US4] Accept quiet settings in `IMPL/sources.go` and `CE/api_sources.go`, validating data-model.md `change_source.quiet_enabled` and `change_source.quiet_window_seconds`. Check `AuthorizeCreateSilence` with a general silence in every affected org when quieting is turned on, and audit the change (FR-034; research.md R10)
- [X] T105 [US4] Close a source's windows in the same transaction as disable, delete, quieting off and owning-org deletion, in `IMPL/sources.go` and `IMPL/orgs.go` (FR-039; depends on T099, T104)
- [X] T106 [US4] Add the `open_windows` gauge to `IMPL/metrics.go`, read from the database, and removal of closed windows to `IMPL/cleanup.go` (depends on T099)
- [X] T107 [US4] Run `make gen-go` to update `pkg/server/wire_gen.go` for the new Alerting dependency, and `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` for quiet settings (depends on T103, T104)

### Frontend for User Story 4

- [X] T108 [US4] Regenerate the API clients and extend `FE/api/changeEventsApi.ts` (depends on T107)
- [X] T109 [US4] Build the **Quiet during deploys** fields in `FE/sources/QuietFields.tsx` and use them in `FE/sources/SourceForm.tsx`, with an explanation of what is silenced and tests for each server error (depends on T108)
- [X] T110 [P] [US4] Show why quieting did or did not happen, for every data-model.md `change_event.quiet_status` value, in `FE/events/QuietStatus.tsx`, used by `FE/events/EventDetail.tsx` (depends on T108, T089)
- [X] T111 [P] [US4] Link silences created by a source to their event in `public/app/features/alerting/unified/components/silences/SilenceDetails.tsx` and `SilencesTable.tsx`. Accept only same-origin event page links, because anyone who can create silences can write a comment, with tests (depends on T091)

**Checkpoint**: Quieting works for the owning org and cannot outlast its limits

---

## Phase 7: User Story 5 - Feed one source from several tools (Priority: P2)

**Goal**: One source accepts Argo CD deliveries as well as GitHub, GitLab or Generic ones.

**Independent Test**: Turn on Argo CD deliveries for a GitHub source, send one delivery from each tool, and check that both appear under that source (quickstart.md section 7 for the credential).

### Backend tests for User Story 5

- [X] T112 [P] [US5] Add Argo CD payloads in `IMPL/formats/testdata/` and tests in `IMPL/formats/argocd_test.go`: every Argo CD mapping row, one marker for `on-sync-succeeded` and `on-deployed`, and a repeated "running" notification told apart from a replay
- [X] T113 [P] [US5] Add contract tests in `pkg/tests/api/changeevents/argocd_test.go`: two tools on one source, refusal when Argo CD is off, at the ordinary URL, and for other formats at the Argo CD URL, unsupported events ignored, and independent rotation. Search logs, spans and error responses for the planted credential, with and without `serve_from_sub_path` (FR-012)

### Backend implementation for User Story 5

- [X] T114 [US5] Check against the supported Argo CD versions which notification fields change during a sync and whether triggers repeat while it runs. Record the answers in `specs/001-change-events/research.md` R7, and adjust the documented template and trigger in `specs/001-change-events/contracts/ingest-api.md` if needed
- [X] T115 [US5] Implement Argo CD authentication and mapping in `IMPL/formats/argocd.go`. The deployment ID is the application name plus synced revision, and ordering uses the operation's `startedAt` (depends on T114)
- [X] T116 [US5] Allow type `argocd` and the setting data-model.md `change_source.argocd_enabled` in `IMPL/sources.go`. Generate the credential, stored under data-model.md `change_source_secret.kind`, on create or first turn-on, and support its rotation in `IMPL/secrets.go`
- [X] T117 [US5] Add `POST /api/change-events/ingest/{sourceUID}/argocd/{credential}` to `CE/api_ingest.go` and the format to `IMPL/receive.go`, and return `argocdUrl` only from the requests that generate it in `CE/api_sources.go` (depends on T115, T116)
- [X] T118 [US5] Run `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` (depends on T117)

### Frontend for User Story 5

- [X] T119 [US5] Regenerate the API clients and extend `FE/api/changeEventsApi.ts` (depends on T118)
- [X] T120 [US5] Add the Argo CD type, the **Accept Argo CD deliveries** switch, the show-once URL and the notification template to `FE/sources/SourceForm.tsx`, `FE/sources/SetupInstructions.tsx` and `FE/sources/RotateCredentialModal.tsx`, with tests (depends on T119)

**Checkpoint**: All four formats work, and no format can be used to bypass another's credential

---

## Phase 8: User Story 6 - Share one source with many orgs (Priority: P3)

**Goal**: One source posts to several orgs, each of which can remove itself.

**Independent Test**: As an admin of orgs A and B but only a Viewer in C, add B to a source in A and confirm that events reach both. Confirm that adding C is refused (quickstart.md section 6).

### Backend tests for User Story 6

- [X] T121 [P] [US6] Add contract tests in `pkg/tests/api/changeevents/orgs_test.go`: `org-forbidden` for a Viewer, a non-member, a server admin who is not a member, and a missing org, all with the same response and nothing saved; unrelated edits without permission in listed orgs; self-removal; and refusal to add the org back
- [X] T122 [P] [US6] Add `TestIntegration*` tests in `IMPL/orgs_test.go`: 15 receiving orgs, delivery after the creator's account is removed, one failing org, an org removed while tasks are queued, and test events staying in the owning org

### Backend implementation for User Story 6

- [X] T123 [P] [US6] Implement permission checks in another org with `authn.Service.ResolveIdentity` in `CE/accesscontrol.go`, without falling back to global permissions for non-members (research.md R10)
- [X] T124 [US6] Implement adding, removing, self-removal and reactivation in `IMPL/orgs.go`, following data-model.md `change_source_org.state` and `change_source_org.added_by`. Check only the orgs a request adds, and include the silence permission when quieting is on (depends on T123)
- [X] T125 [US6] Queue one publish task per active receiving org in `IMPL/receive.go`, and check membership again in `IMPL/publish.go` (depends on T124)
- [X] T126 [US6] Close the affected windows in the same transaction when an org is removed, removes itself or is deleted, and close windows in other orgs before a deleted org's sources are removed, in `IMPL/orgs.go`. Test in `IMPL/orgs_test.go` (depends on T124, T105)
- [X] T127 [US6] Add `alsoPostTo`, `eligible-orgs` and the `incoming` routes to `CE/api_sources.go`, returning only the fields in contracts/management-api.md. Audit changes in each org concerned in `IMPL/audit.go` (depends on T124)
- [X] T128 [US6] Run `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` (depends on T127)

### Frontend for User Story 6

- [X] T129 [US6] Regenerate the API clients and extend `FE/api/changeEventsApi.ts` (depends on T128)
- [X] T130 [P] [US6] Build the **Also post to** picker in `FE/sources/AlsoPostToField.tsx` and use it in `FE/sources/SourceForm.tsx`, offering only eligible orgs and showing orgs that removed themselves, with tests (depends on T129)
- [X] T131 [P] [US6] Build the list of outside sources with **Remove from this organization** in `FE/sources/IncomingSourcesPage.tsx` and its route in `public/app/routes/routes.tsx`, with tests (depends on T129)

**Checkpoint**: Events reach every listed org, and no org can be added without permission there

---

## Phase 9: User Story 7 - Troubleshoot a missing or mislabelled event (Priority: P3)

**Goal**: Source managers in the owning org can read the raw delivery and resend it safely.

**Independent Test**: Open the same event as a source manager and as a Viewer, and compare what each can see in the interface and in responses (quickstart.md section 5).

### Backend tests for User Story 7

- [X] T132 [P] [US7] Add contract tests in `pkg/tests/api/changeevents/delivery_test.go`: `404` for Viewers and for source managers in receiving orgs, `no-store`, and body removal with its event. Search timeline, annotation and event responses for planted body and provider error text (SC-005)

### Backend implementation for User Story 7

- [X] T133 [US7] Add the single store method that reads the restricted columns, data-model.md `change_delivery.body`, `change_delivery.enrich_status` and `change_delivery.enrich_detail`, in `IMPL/store_deliveries.go`
- [X] T134 [US7] Implement `GET /api/change-events/events/{eventUID}/delivery` in `CE/api_events.go` for source readers in the owning org, including the quieting error, and compute `canViewDelivery` (depends on T133)
- [X] T135 [US7] Run `make swagger-gen` to update `public/api-merged.json` and `public/openapi3.json` (depends on T134)

### Frontend for User Story 7

- [X] T136 [US7] Regenerate the API clients and extend `FE/api/changeEventsApi.ts` (depends on T135)
- [X] T137 [P] [US7] Implement the curl builder in `FE/utils/curlBuilder.ts` as described under "Copy as curl" in contracts/timeline-api.md. Test in `FE/utils/curlBuilder.test.ts` by running generated commands in a real shell against a stub `curl`, with bodies containing quotes, `$()`, backticks, newlines, non-ASCII text and the default delimiter (FR-032)
- [X] T138 [US7] Build the raw delivery view in `FE/events/RawDelivery.tsx` and show it in `FE/events/EventDetail.tsx` when `canViewDelivery` is true: formatted JSON as text, provider error, quieting error, **Copy as curl**, and a note that resending usually returns `duplicate`, with tests (depends on T136, T137, T089)

**Checkpoint**: Troubleshooting works without exposing raw deliveries to anyone else

---

## Phase 10: User Story 8 - Manage sources as configuration (Priority: P3)

**Goal**: Sources can be provisioned from files and managed fully through the API.

**Independent Test**: Start an instance with a source file and confirm that the source exists, works and cannot be changed in the interface (quickstart.md section 8).

### Backend tests for User Story 8

- [X] T139 [P] [US8] Add sample files in `pkg/services/provisioning/changesources/testdata/` and tests in `pkg/services/provisioning/changesources/config_reader_test.go`: the example in contracts/configuration.md, environment expansion, defaults, short secrets, and errors that name the file, source and field but never a value, including YAML type errors
- [X] T140 [P] [US8] Add `TestIntegration*` tests in `pkg/services/provisioning/changesources/changesources_test.go`: create, update, a changed secret treated as a rotation, delete, a source left out of the files, emergency turn-off surviving a reload, and an org that removed itself (research.md R17)
- [X] T141 [P] [US8] Add contract tests in `pkg/tests/api/changeevents/provisioning_test.go` for the `provisioned` error and its exceptions, the reload permission, and every source setting surviving a create, read and update through the API, as Terraform needs (FR-002)

### Backend implementation for User Story 8

- [X] T142 [P] [US8] Implement the file types and reader in `pkg/services/provisioning/changesources/types.go` and `config_reader.go`, using the `values` types and following contracts/configuration.md
- [X] T143 [US8] Refuse changes to provisioned sources, except those listed in contracts/management-api.md, in `IMPL/sources.go`, using data-model.md `change_source.provisioned_from` and `change_source.emergency_off`
- [X] T144 [US8] Add a provisioning entry point in `IMPL/provisioning.go` that accepts chosen credentials and any org. Follow data-model.md `change_source_secret.value` for minimum length, and `change_source.provisioned_from`, `change_source.provisioned_orgs` and `change_source.emergency_off` for reloads (depends on T143, T124)
- [X] T145 [US8] Implement the provisioner in `pkg/services/provisioning/changesources/changesources.go` and call it from `pkg/services/provisioning/provisioning.go` after orgs exist, only when the toggle is on. Update `provisioning_mock.go` and tests (depends on T142, T144)
- [X] T146 [US8] Add the reload endpoint to `pkg/api/admin_provisioning.go`, its route to `pkg/api/api.go` and the scope `provisioners:change-sources` to `pkg/api/accesscontrol.go`, then run `make gen-go` and `make swagger-gen` (depends on T145)
- [X] T147 [P] [US8] Add `conf/provisioning/change-sources/sample.yaml`, fully commented out, and copy it in `packaging/deb/control/postinst` and `packaging/rpm/control/postinst` as for data sources

### Frontend for User Story 8

- [X] T148 [US8] Show provisioned sources as read-only with a badge and an emergency turn-off in `FE/sources/SourceListPage.tsx` and `FE/sources/SourceForm.tsx`, with tests

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Analytics, documentation, security testing and load testing

- [X] T149 [P] Report source counts by type with `usagestats` in `IMPL/usage.go`, without names or labels, with tests (FR-062)
- [X] T150 [P] Report whether a loaded dashboard uses the Changes annotation with `reportInteraction` in `FE/dashboard/changesAnalytics.ts`, without labels or content, with tests (FR-062)
- [X] T151 [P] Write setup guides for GitHub, GitLab, Argo CD and Generic, replacing hand-built scripts, reading changes, who can see events, quieting, and responding to a leaked credential in `docs/sources/administration/change-events/index.md`. Read `docs/AGENTS.md` first. State that reverse proxies may log the Argo CD URL, that notifications resume at the next group interval, and that enrichment does not support proxies (FR-063)
- [X] T152 [P] Document the settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, including that rate limits apply per instance, and recommend a retention setting for API annotations
- [X] T153 [P] Document the provisioning file in `docs/sources/administration/provisioning/index.md`
- [X] T154 [P] Document the actions and fixed roles in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `rbac-fixed-basic-role-definitions/index.md`
- [X] T155 [P] Document the Changes annotation in `docs/sources/visualizations/dashboards/build-dashboards/annotate-visualizations/index.md`
- [X] T156 Add an end-to-end leak test in `pkg/tests/api/changeevents/leaks_test.go` that plants a signing secret, an Argo CD credential, a host token and a body marker, exercises every route, and searches logs, spans, metrics, errors and responses (FR-005, SC-005)
- [X] T157 Add tests in `pkg/tests/api/changeevents/toggle_test.go` that every route returns `404` with the toggle off, that no new events or windows are created, and that open windows end at their set time
- [X] T158 Run `make i18n-extract`, and check that every string in `FE/` is translatable
- [X] T159 Add a load script in `devenv/change-events-load/main.go` that sends 50 signed deliveries per second for 10 minutes, run it against PostgreSQL, and record the results against SC-002 in `specs/001-change-events/quickstart.md`
- [X] T160 Run the "Automated checks" in `specs/001-change-events/quickstart.md`, including the PostgreSQL and MySQL matrix, `make lint-go`, `pnpm lint` and `pnpm typecheck`, and fix any failures
- [X] T161 Work through sections 1 to 8 of `specs/001-change-events/quickstart.md` on a running instance and correct any step that does not match

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User stories (Phases 3 to 10)**: Depend on Foundational and on the stories shown below
- **Polish (Phase 11)**: Depends on the stories being released

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─ US2 ─┬─ US4 ── US6 ── US8
                            │       └─ US5
                            └─ US3 ── US7
```

| Story | Needs | Reason |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Acts on sources created in US1 |
| US3 (P2) | US1 | Enriches and displays events from US1 |
| US4 (P2) | US1, US2 | Disable and delete must close windows. Two frontend tasks (T110, T111) also need event detail and the event page from US3 |
| US5 (P2) | US1, US2 | Uses rotation from US2 |
| US6 (P3) | US1, US2, US4 | Only T126 and the silence permission check need US4. The rest can start after US2 |
| US7 (P3) | US1, US3 | Shows enrichment errors inside event detail. The quieting error stays empty without US4 |
| US8 (P3) | All settings it provisions: US3, US4, US5, US6 | The file covers every source setting |

### Within Each User Story

- Tests are written first and must fail before the implementation
- Store and format code, then service code, then routes, then `make swagger-gen`, then the frontend
- `IMPL/sources.go`, `CE/api_sources.go`, `IMPL/publish.go`, `IMPL/service.go`, `FE/sources/SourceForm.tsx`, `FE/api/changeEventsApi.ts` and generated files are changed by several stories. People working in parallel must coordinate on them and regenerate after merging

### Parallel Opportunities

- **Setup**: T002 to T005
- **Foundational**: T010 and T006 can start together. After T007, T014 can run beside T012. T016 and T019 can start after T004
- **US1**: all six test tasks; then T027, T028, T029, T032, T033, T037, T038, T039 and T042; then the three formats
- **After US2**: US3, US4 and US5 can be built by different people
- **Polish**: T149 to T155

---

## Parallel Examples

```bash
# User Story 1: formats, once T032 and T033 are done
Task: "T034 GitHub authentication and mapping in IMPL/formats/github.go"
Task: "T035 GitLab authentication and mapping in IMPL/formats/gitlab.go"
Task: "T036 Generic authentication and mapping in IMPL/formats/generic.go"

# User Story 2: dialogs, once T070 is done
Task: "T072 Rotate dialog in FE/sources/RotateCredentialModal.tsx"
Task: "T073 Recently deleted in FE/sources/RecentlyDeletedPage.tsx"

# User Story 3: lookups, once T079 is done
Task: "T080 GitHub lookups in IMPL/enrich/github.go"
Task: "T081 GitLab lookups in IMPL/enrich/gitlab.go"

# User Story 4: tests
Task: "T096 Transition tests in IMPL/windows_test.go"
Task: "T097 Reconciler tests in IMPL/reconciler_test.go"
Task: "T098 Contract tests in pkg/tests/api/changeevents/quiet_test.go"

# User Story 5: tests
Task: "T112 Argo CD format tests in IMPL/formats/argocd_test.go"
Task: "T113 Argo CD contract tests in pkg/tests/api/changeevents/argocd_test.go"

# User Story 6: interface, once T129 is done
Task: "T130 Also post to picker in FE/sources/AlsoPostToField.tsx"
Task: "T131 Outside sources in FE/sources/IncomingSourcesPage.tsx"

# User Story 7: independent of the endpoint
Task: "T132 Contract tests in pkg/tests/api/changeevents/delivery_test.go"
Task: "T137 Curl builder in FE/utils/curlBuilder.ts"

# User Story 8: tests and file reader
Task: "T140 Provisioner tests in pkg/services/provisioning/changesources/changesources_test.go"
Task: "T147 Sample file in conf/provisioning/change-sources/sample.yaml"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational
2. Complete User Story 1, then stop and run quickstart.md sections 1 and 2
3. Complete User Story 2 before anyone outside the team uses the feature. The spec requires that the ability to cut off a source ships with the ability to create one

User Story 1 is enough for a demo. User Stories 1 and 2 together are the MVP for release.

### Incremental Delivery

1. US1 and US2: internal dogfood
2. US3, US4 and US5: context, quieting and Argo CD
3. US6, US7 and US8: many orgs, troubleshooting and provisioning
4. Polish: documentation and load test, before public preview

Each step is at least one backend PR followed by one frontend PR, all behind the `changeEvents` toggle. This follows the delivery order in plan.md, except as recorded under "Decisions made while generating tasks".

---

## Notes

- The eight departures from the PRD in spec.md are still unconfirmed. plan.md asks for confirmation before delivery step 2, which starts with US1. Refusing deliveries to deleted sources affects US2, and the separate Argo CD URL affects US5.
- Shared code changed in Phase 2 needs review from its owning teams (plan.md, "Changes in shared code").
- Do not edit generated files by hand. Run the command named in the task.
- Do not run `git push` without explicit human approval (`AGENTS.md`).
- Turning the toggle on by default in 14.0 is a later release change and has no task here.

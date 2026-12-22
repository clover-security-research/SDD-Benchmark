---

description: "Task list for Change Events — deploy and change markers from GitHub, GitLab, Argo CD and any CI"
---

# Tasks: Change Events — Deploy and Change Markers from GitHub, GitLab, Argo CD and Any CI

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but the repository's binding guidance (`AGENTS.md` → "Write tests for new functionality", `testing/synctest` instead of sleeps, `TestIntegration*` only for SQL-matrix tests) and the plan's Technical Context/quickstart define a test strategy. Test tasks are listed first in each story and should fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US9)
- Field constraints are cited as `data-model.md <table>.<column>` or `data-model.md ChangeEventData.<field>`; data-model.md is the canonical source, constraints are not repeated here

## Path Conventions

Grafana monorepo (see plan.md "Project Structure"):

- Backend service: `pkg/services/changeevents/` (sub-packages `ingest/`, `formats/`, `normalize/`, `queue/`, `windows/`, `enrich/`)
- HTTP-level tests: `pkg/tests/api/changeevents/`
- Frontend feature: `public/app/features/change-events/`
- E2E: `e2e-playwright/various-suite/change-events.spec.ts`

## Decisions taken during task generation (nobody available to ask)

- **D1 – Tests included** for the reason given under **Tests** above.
- **D2 – US1 checks results through the existing annotations API.** US1's Independent Test mentions the Changes annotation query, which is built in US2. US1 is checked with `GET /api/annotations?tags=change` (FR-058, unchanged) so it does not depend on US2. The dashboard marker check moves to US2.
- **D3 – All four formats are authenticated in US1** (GitHub HMAC, GitLab token, Generic timestamped HMAC, Argo CD secret header), because US1's Independent Test sends "each supported format". US5 adds what is specific to it: the URL-only Argo CD opt-in, the `verified=false` path, the rule that detection never lowers the auth bar, and the tests where several tools share one source.
- **D4 – One migration file holds all tables** (`change_events_mig.go`), created in Phase 2, so the migration golden file only needs regenerating once (research R16). The human step is its own task (T012).
- **D5 – HTTP tests live in `pkg/tests/api/changeevents/`** (plan.md). quickstart.md's `./pkg/services/changeevents/api/...` path is treated as a typo; T135 runs the plan path.
- **D6 – Fan-out to "Also post to" orgs is US7.** In US1–US6 the ingest transaction enqueues jobs for the owning org only, through one function (`resolveTargetOrgs`) that US7 extends. Event writes are already keyed per org (`change_event` unique `(delivery_id, org_id)`), so nothing else changes.
- **D7 – "End open deploy windows" on disable/delete (US8) calls the windows package from US4.** If US8 is built before US4, the option is a no-op that returns an empty result. The task notes this.
- **D8 – Docs go under `docs/sources/setup-grafana/configure-grafana/change-events/`** and follow `docs/AGENTS.md`.
- **D9 – PR split follows plan.md** (PR-B1..B4 backend, PR-F1..F3 frontend). Backend and frontend tasks of one story go in separate PRs. No `git push` without human approval (AGENTS.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, settings and empty package/folder layout

- [X] T001 Register the `changeEvents` feature toggle (Stage `FeatureStagePublicPreview`, `Expression: "false"`, `Generate{LegacyGo, LegacyFrontend, React: true}` per research R2) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` to regenerate `pkg/services/featuremgmt/toggles_gen.*` and `packages/grafana-data/src/types/featureToggles.gen.ts`
- [X] T002 [P] Add the `[change_events]` section (`max_deliveries_per_minute=600`, `max_sources_per_org=100`, `deleted_retention_days=30`, `enrichment_enabled=true`, with the comments from contracts/provisioning-config-metrics.md) to `conf/defaults.ini` and a commented copy to `conf/sample.ini`
- [X] T003 [P] Create `ChangeEventsSettings` (with `MaxBodyBytes` fixed at 5 MiB) and its parser `readChangeEventsSettings` on `setting.Cfg` in `pkg/setting/setting_change_events.go`, called from `pkg/setting/setting.go`; add a unit test for defaults and overrides in `pkg/setting/setting_change_events_test.go`
- [X] T004 [P] Create the backend package skeleton with `doc.go` files for `pkg/services/changeevents/`, `pkg/services/changeevents/ingest/`, `pkg/services/changeevents/formats/`, `pkg/services/changeevents/normalize/`, `pkg/services/changeevents/queue/`, `pkg/services/changeevents/windows/`, `pkg/services/changeevents/enrich/` and `pkg/services/provisioning/changesources/`
- [X] T005 [P] Create the frontend feature folder layout (`api/`, `admin/`, `drawer/`, `event/`, `panels/`, `utils/`) with an index barrel in `public/app/features/change-events/index.ts`
- [X] T006 [P] Add `ChangeSourcesRead = 'changesources:read'` and `ChangeSourcesWrite = 'changesources:write'` to `AccessControlAction` in `public/app/types/accessControl.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, RBAC, store, secrets, service wiring, metrics and the API/route skeleton that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create migration `addChangeEventsMigrations` with all eight tables, their columns, defaults and indexes exactly as defined in data-model.md §1–§8 (`change_source` incl. addendum `change_source.disabled_before_delete`, `change_source_target`, `change_delivery`, `change_event_job`, `change_event`, `change_deploy_window`, `change_delivery_dedup`, `change_enrichment_cache`) in `pkg/services/sqlstore/migrations/change_events_mig.go`, and register it in `pkg/services/sqlstore/migrations/migrations.go`
- [X] T008 [P] Define Go models and enums in `pkg/services/changeevents/models.go`: `ChangeSource` (`data-model.md change_source.type`, `change_source.state` enums), `SourceTarget`, `Delivery` (`data-model.md change_delivery.format`, `change_delivery.result` enums), `Job` (`data-model.md change_event_job.kind`, `change_event_job.state` enums), `ChangeEventData` (data-model.md §5a), `ChangeEventRow`, `DeployWindow` (`data-model.md change_deploy_window.state` enum), DTOs `ChangeSourceDTO`/`DeliveryDTO` and `CreateChangeSourceCommand`/`UpdateChangeSourceCommand` per contracts/management-api.md
- [X] T009 [P] Define errutil-based public errors (not found 404, gone 410, unauthorized 401, payload too large 413, rate limited 429, invalid payload 400, provisioned 403, version conflict 409, name taken 409, source limit 422) with the fixed response bodies from contracts/ingest-api.md in `pkg/services/changeevents/errors.go`
- [X] T010 [P] Define actions `changesources:read`/`changesources:write`, scopes `changesources:*`/`changesources:uid:<uid>`, scope resolver and fixed roles `fixed:changesources:reader`/`fixed:changesources:writer` granted to basic role Admin (data-model.md §9, research R12) registered through `DeclareFixedRoles` in `pkg/services/changeevents/accesscontrol.go`
- [X] T011 Implement the `Store` interface and SQL implementation for sources (create, get by uid/id, list by org+state+query, update with `data-model.md change_source.version` optimistic concurrency, set state, count non-deleted per org), deliveries (insert, list recent, trim to 200 per source per data-model.md §3) and `change_event` rows (insert annotation+row in one transaction, get by `(org_id, uid)`) in `pkg/services/changeevents/store.go` and `pkg/services/changeevents/store_sql.go` (depends on T007, T008)
- [ ] T012 **HUMAN STEP – stop and ask a human** to run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden` and commit `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`; agents must not edit that file (research R16, plan gate G10) (depends on T007)
- [X] T013 [P] Implement signing-secret generation (32 random bytes, base64url, `gce_` prefix per research R8), source UID generation per `data-model.md change_source.uid`, encrypt/decrypt with `secrets.Service` (`WithoutScope`, always outside DB transactions) and a 60 s decrypted-secret cache keyed by source id + `updated`, with local invalidation, in `pkg/services/changeevents/secrets.go`
- [X] T014 [P] Register the four metric families with bounded labels from contracts/provisioning-config-metrics.md on the Wire-injected `prometheus.Registerer` (single registration per `contribute/backend/instrumentation.md`) in `pkg/services/changeevents/metrics.go`
- [X] T015 [P] Implement label normalisation in `pkg/services/changeevents/normalize/labels.go`: merge `data-model.md change_source.default_labels` with delivery labels (delivery wins), drop delivery keys starting `change_`, and apply the limits of `data-model.md ChangeEventData.labels`, recording extras in `data-model.md ChangeEventData.droppedLabels`. Add table tests (incl. US1-AC5 merge example and spoofed `change_source`) in `pkg/services/changeevents/normalize/labels_test.go`
- [X] T016 [P] Implement link and text normalisation in `pkg/services/changeevents/normalize/event.go`: keep only http/https absolute links per `data-model.md ChangeEventData.links`, cap `data-model.md ChangeEventData.commits` and `data-model.md ChangeEventData.message`, validate `data-model.md ChangeEventData.kind`, build annotation tags (`change`, `change_kind:*`, `change_source:*`, `service:*`, `env:*`, `<k>:<v>` per data-model.md §5a) and the one-line summary (FR-031). Add table tests in `pkg/services/changeevents/normalize/event_test.go`
- [X] T017 Create the `Service` struct, `ProvideService` Wire provider (deps: `sqlstore`, `annotations.Repository`, `secrets.Service`, `featuremgmt`, `accesscontrol`, `routing.RouteRegister`, `httpclient.Provider`, `MultiOrgAlertmanager`, `serverlock`, `prometheus.Registerer`, `setting.Cfg`), a `registry.BackgroundService` `Run` that starts the (initially empty) worker and hourly cleanup loops and idles while the toggle is off (research R17) in `pkg/services/changeevents/service.go`; register in `pkg/server/wire.go` and run `make gen-go` (depends on T011, T013, T014)
- [X] T018 Create the route skeleton in `pkg/services/changeevents/api.go`: the `/api/change-events` group with `middleware.ReqSignedIn` + `ac.Middleware`, a toggle check returning 404 when `changeEvents` is off on every route, and a separate unauthenticated `POST /api/change-events/ingest/:sourceUID` route that is mounted without `ReqSignedIn` and handed to the ingest handler (depends on T017)
- [X] T019 [P] Create the base RTK Query slice (`changeEventsApi`, base URL `/api/change-events`, tag types `Source`, `Delivery`, `Timeline`, `Incoming`) and TypeScript types mirroring the DTOs in contracts/management-api.md and contracts/timeline-api.md in `public/app/features/change-events/api/changeEventsApi.ts` and `public/app/features/change-events/types.ts`, and register the slice in `public/app/store/configureStore.ts`
- [X] T020 [P] Add the "Change events" Administration → General nav entry (only when `changeEvents` is on and the user has `changesources:read`) in `pkg/services/navtree/navtreeimpl/admin.go`, and lazy admin routes `/admin/change-events`, `/admin/change-events/new`, `/admin/change-events/:uid`, `/admin/change-events/:uid/edit`, `/admin/change-events/deleted`, `/admin/change-events/incoming` with a placeholder page in `public/app/routes/routes.tsx`
- [X] T021 [P] Write `TestIntegrationChangeEventsStore` (source CRUD, unique `(org_id, name)`, version conflict, delivery trim, `change_event` unique `(delivery_id, org_id)`) in `pkg/services/changeevents/store_sql_test.go`, and secret round-trip/cache tests using `testing/synctest` in `pkg/services/changeevents/secrets_test.go`

**Checkpoint**: Schema migrated (after human golden update), service wired, routes answer 404 with the toggle off. User story work can start.

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see deploy markers (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source and gets an ingest URL plus a secret shown once. Correctly authenticated GitHub, GitLab, Generic and Argo CD deliveries are acknowledged quickly and written asynchronously as org-level `change` annotations.

**Independent Test**: Create a source through the API/UI. Send a correctly signed delivery for each format to the ingest URL and check for `202 accepted`. Within 5 s, `GET /api/annotations?tags=change&type=annotation` returns the event with the expected kind, message and merged labels (D2). Wrong signature → 401; GitHub `star` → 202 ignored; Generic timestamp older than 5 min → 401 (quickstart §1–§2).

### Tests for User Story 1 ⚠️

- [X] T022 [P] [US1] Table tests for format detection order (FR-010) with header/User-Agent/`app`-body cases in `pkg/services/changeevents/formats/detect_test.go`
- [X] T023 [P] [US1] Table tests for authentication of all four formats against current secret, missing/invalid signature and token, Generic timestamp ±300 s via `testing/synctest`, and each reason code from contracts/ingest-api.md in `pkg/services/changeevents/formats/auth_test.go`
- [X] T024 [P] [US1] Mapping tests using recorded payloads in `pkg/services/changeevents/formats/testdata/` (GitHub `deployment`, `deployment_status` states, `push` default/non-default branch, `release`, `star`; GitLab `Deployment Hook`, `Push Hook`, `Release Hook`; Argo CD triggers; Generic valid/unknown kind/malformed) in `pkg/services/changeevents/formats/mapping_test.go`
- [X] T025 [P] [US1] Unit tests for the ingest handler status ladder (toggle off 404, >5 MiB 413 before HMAC, unknown 404, disabled/deleted 410, 429 + `Retry-After`, 401, 400, 202 ignored/duplicate/accepted) using a fake store in `pkg/services/changeevents/ingest/handler_test.go`
- [X] T026 [P] [US1] `TestIntegrationChangeEventsQueue`: job claim race between two workers, stale `running` reset after 2 min, backoff and `failed` after the attempt limit, exactly-once write per `(delivery_id, org_id)` across a simulated crash after commit, in `pkg/services/changeevents/queue/worker_test.go`
- [X] T027 [P] [US1] `TestIntegrationChangeEventsDedup`: GitHub/GitLab delivery ids deduplicated for 24 h, Generic signature for 5 min, expired rows pruned, in `pkg/services/changeevents/ingest/dedup_test.go`
- [X] T028 [P] [US1] HTTP test: create a source as Admin (secret returned once, absent from GET/list), send a signed delivery of each format, poll `/api/annotations?tags=change` until the event appears with the merged labels, and check that annotation `data` has no raw body, in `pkg/tests/api/changeevents/ingest_test.go`
- [X] T029 [P] [US1] Jest/RTL tests for the new-source form (validation, type-specific setup instructions, secret revealed once with copy buttons) and Send test event result in `public/app/features/change-events/admin/SourceEditPage.test.tsx` and `public/app/features/change-events/admin/SourceDetailPage.test.tsx`

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement format detection (header → User-Agent → top-level `app` object → generic) in `pkg/services/changeevents/formats/detect.go`
- [X] T031 [P] [US1] Implement a shared constant-time helper (`hmac.Equal`/`subtle.ConstantTimeCompare`) and per-format authenticators (GitHub `X-Hub-Signature-256`, GitLab `X-Gitlab-Token`, Generic timestamped `v1=` signature with injectable clock, Argo CD `X-Grafana-Change-Secret`) returning the reason codes from contracts/ingest-api.md, each accepting a list of candidate secrets, in `pkg/services/changeevents/formats/auth.go`
- [X] T032 [P] [US1] Implement GitHub mapping (kinds, `deployment_id`, commit refs, `service` = repository name when no default `service`, `env` from environment; unsupported events and non-default-branch pushes → ignored) per contracts/ingest-api.md "Mapping" in `pkg/services/changeevents/formats/github.go`
- [X] T033 [P] [US1] Implement GitLab mapping (Deployment/Push/Release hooks, status → kind, `deployment_id`, commit refs) in `pkg/services/changeevents/formats/gitlab.go`
- [X] T034 [P] [US1] Implement Argo CD mapping (`trigger` → kind, `deployment_id` = `<app.metadata.name>@<revision>`, repoURL + revision, `labels` object) in `pkg/services/changeevents/formats/argocd.go`
- [X] T035 [P] [US1] Implement Generic payload parsing (required `kind`/`message`, `time` default, unknown fields ignored; unknown kind → 400 with `validKinds` per `data-model.md ChangeEventData.kind`) in `pkg/services/changeevents/formats/generic.go`
- [X] T036 [P] [US1] Implement the per-source token-bucket limiter (`golang.org/x/time/rate`, limit from `max_deliveries_per_minute`, burst = limit/6, bounded LRU by source UID, `Retry-After` computation) in `pkg/services/changeevents/ingest/ratelimit.go`
- [X] T037 [P] [US1] Implement dedup insert-if-absent with key formats and expiry from `data-model.md change_delivery_dedup.dedup_key` and `change_delivery_dedup.expires_at`, run inside the ingest transaction, in `pkg/services/changeevents/ingest/dedup.go`
- [X] T038 [US1] Implement the ingest handler with the fixed processing order from contracts/ingest-api.md (toggle → `MaxBytesReader` → source lookup → rate limit → detect → auth → map/normalise → dedup → one transaction that inserts the `change_delivery` row and one `write` job per org from `resolveTargetOrgs`, which returns only the owning org for now (D6)). Record every outcome as a delivery row with the `data-model.md change_delivery.reason` code (no body, FR-018), write one Info log line per FR-056 and increment `deliveries_total`. Files: `pkg/services/changeevents/ingest/handler.go`, mounted from `pkg/services/changeevents/api.go` (depends on T030–T037)
- [X] T039 [US1] Implement the DB job queue worker (500 ms poll, conditional claim with `claimed_by`/`claimed_at`, backoff, stale reset, attempt limit, `last_error` sanitised per `data-model.md change_event_job.last_error`, `processing_lag_seconds`) with a job-kind dispatcher in `pkg/services/changeevents/queue/worker.go`, and start it from `Service.Run` in `pkg/services/changeevents/service.go`
- [X] T040 [US1] Implement the `write` job: save an org-level annotation (`dashboard_id=0`, `user_id=0`, tags and summary from `normalize`, `data.changeEvent` per data-model.md §5a with no raw body) and the `change_event` row in one transaction, storing `data-model.md change_event.raw_body` and only the allow-listed `data-model.md change_event.raw_headers`; treat a unique violation on `(delivery_id, org_id)` as done. File: `pkg/services/changeevents/jobs_write.go`
- [X] T041 [US1] Implement source service methods `CreateSource`, `GetSource`, `ListSources`, `UpdateSource` with validation of `data-model.md change_source.name`, `change_source.type`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.linked_folders`, `change_source.window_minutes` and `change_source.version` (type immutable on update), secret generation/encryption before the transaction, and `ingestUrl` built from `cfg.AppURL`, in `pkg/services/changeevents/sources.go`
- [X] T042 [US1] Add management handlers with RBAC and swagger annotations (pattern of `pkg/services/correlations/api.go`) for `GET /sources`, `POST /sources` (201 with secret once), `GET /sources/:uid`, `PUT /sources/:uid` in `pkg/services/changeevents/api.go`
- [X] T043 [US1] Implement `POST /sources/:uid/test`: build a sample Generic delivery, sign it server-side with the current secret, and send it through the same ingest handler (FR-007) in `pkg/services/changeevents/api.go` and `pkg/services/changeevents/testevent.go`
- [X] T044 [P] [US1] Add RTK Query endpoints `listSources`, `getSource`, `createSource`, `updateSource`, `sendTestEvent` in `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T045 [P] [US1] Implement `SourcesListPage` (table of name, type, state, last delivery; "New source" button gated by `ChangeSourcesWrite`) in `public/app/features/change-events/admin/SourcesListPage.tsx`
- [X] T046 [US1] Implement `SourceEditPage` (name, type, default labels editor, linked dashboards/folders pickers; client-side validation mirroring `data-model.md change_source.name` and `change_source.default_labels`) in `public/app/features/change-events/admin/SourceEditPage.tsx`
- [X] T047 [US1] Implement `SourceDetailPage` with ingest URL + one-time secret reveal and copy buttons, type-specific setup instructions (GitHub, GitLab, Argo CD template from contracts/ingest-api.md, Generic signing example) in `public/app/features/change-events/admin/SetupInstructions.tsx`, and a Send test event button with the result, in `public/app/features/change-events/admin/SourceDetailPage.tsx`
- [X] T048 [US1] Wire the admin pages into the routes from T020 in `public/app/routes/routes.tsx`, hidden when `config.featureToggles.changeEvents` is off

**Checkpoint**: US1 works on its own. Deliveries from all four formats land as `change` annotations.

---

## Phase 4: User Story 2 - Read changes during an incident (Priority: P1)

**Goal**: Viewers see change markers on dashboards (built-in Changes annotation, on by default for `service` dashboards), a Changes drawer on dashboards and in Explore, event detail, and "Changes in the last 6h" on alert rule pages. Access is controlled by `annotations:read`.

**Independent Test**: Seed events for two services. A dashboard with `$service=payments-api` shows only that service's markers (plus service-less events from sources feeding it) in the annotation layer and the drawer. Explore's Annotations query with tag `change` returns them. A rule labelled `service=payments-api` lists them. A user without annotation read gets nothing (quickstart §3).

### Tests for User Story 2 ⚠️

- [X] T049 [P] [US2] HTTP test for `GET /api/change-events/timeline`: filtering by service/env/kind/source/query/time, service-less events from sources whose default `service` matches or that are linked to `dashboardUID`, `rawAvailable` true only with `changesources:read`, empty result without `annotations:read`, in `pkg/tests/api/changeevents/timeline_test.go`
- [X] T050 [P] [US2] Jest tests for the Changes annotation query execution and frame conversion (summary text, tags, colours by kind, `$service`/`$env` interpolation) in `public/app/plugins/datasource/grafana/changesAnnotation.test.ts`
- [X] T051 [P] [US2] Jest tests for default-on Changes annotation for new dashboards with a `service` variable and its removal by Editors in `public/app/features/dashboard-scene/serialization/annotations.test.ts`
- [X] T052 [P] [US2] RTL tests for `ChangesDrawer` (filters from dashboard variables, free-text filter, list, open detail) and `EventDetail` (enrichment ok, enrichment error reason, unverified badge, XSS payload rendered literally, `javascript:` link not rendered) in `public/app/features/change-events/drawer/ChangesDrawer.test.tsx` and `public/app/features/change-events/event/EventDetail.test.tsx`
- [X] T053 [P] [US2] RTL test for `RuleChangesPanel` (service label → timeline query for now-6h; hidden when the rule has no `service` label) in `public/app/features/change-events/panels/RuleChangesPanel.test.tsx`

### Implementation for User Story 2

- [X] T054 [US2] Implement `Timeline` in `pkg/services/changeevents/timeline.go`. It runs an `annotations.Repository.Find` tag query for `service:<v>` plus one `change_source:<uid>` query per source that feeds the service (default `service` label, or linked to `dashboardUID` directly or through its folder) for events with no `service:` tag, applies the env/kind/source tags, a case-insensitive `query` post-filter and the limit (≤1000), merges and sorts, reshapes `data.changeEvent` into the timeline event, and sets `rawAvailable` from `changesources:read`, per contracts/timeline-api.md
- [X] T055 [US2] Add the `GET /api/change-events/timeline` handler guarded by `annotations:read` on `annotations:type:organization` in `pkg/services/changeevents/api.go`
- [X] T056 [P] [US2] Add the `getTimeline` RTK Query endpoint in `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T057 [P] [US2] Implement client utils: summary fallback, kind colour map, safe-link filter (http/https only), label helpers in `public/app/features/change-events/utils/summary.ts`, `public/app/features/change-events/utils/links.ts` and `public/app/features/change-events/utils/labels.ts`
- [X] T058 [US2] Add `GrafanaAnnotationType.Changes = 'changes'` and the query shape `{ type, service?, env?, sources? }` in `public/app/plugins/datasource/grafana/types.ts`, execute it against the timeline API and convert results to annotation frames in `public/app/plugins/datasource/grafana/changesAnnotation.ts`, and route it from `public/app/plugins/datasource/grafana/datasource.ts`
- [X] T059 [US2] Add the "Changes" option and service/env/sources fields to `public/app/plugins/datasource/grafana/components/AnnotationQueryEditor.tsx`
- [X] T060 [US2] Add the default "Changes" annotation (`enable: true`, `builtIn: 0`) for new dashboards with a `service` variable, and on load for dashboards linked to a source directly or via their folder, in `public/app/features/dashboard-scene/serialization/annotations.ts`
- [X] T061 [P] [US2] Implement `EventDetail` (message, author, commits and PR/MR enrichment or failure reason, labels, dropped labels, source name, received time, verification status, window status; text nodes only) in `public/app/features/change-events/event/EventDetail.tsx`
- [X] T062 [US2] Implement `ChangesDrawer` and `ChangesDrawerButton` (time range and `service`/`env` variables from the scene or Explore, free-text filter, timeline list, opens `EventDetail`) in `public/app/features/change-events/drawer/ChangesDrawer.tsx` and `public/app/features/change-events/drawer/ChangesDrawerButton.tsx`
- [X] T063 [US2] Mount `ChangesDrawerButton` next to the time picker on dashboards (toggle on and `annotations:read`) in `public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx` and `public/app/features/dashboard-scene/scene/NavToolbarActions.tsx`
- [X] T064 [P] [US2] Mount `ChangesDrawerButton` in Explore in `public/app/features/explore/ExploreToolbar.tsx`
- [X] T065 [US2] Implement `RuleChangesPanel` ("Changes in the last 6h" for the rule's `service` label) in `public/app/features/change-events/panels/RuleChangesPanel.tsx`, and render it on the rule detail page in `public/app/features/alerting/unified/components/rule-viewer/RuleViewer.tsx`, following `public/app/features/alerting/unified/AGENTS.md`

**Checkpoint**: US1 + US2 make up the MVP. Changes are recorded and visible wherever users already look.

---

## Phase 5: User Story 3 - Troubleshoot a delivery (Priority: P2)

**Goal**: Source readers see recent delivery attempts with results and reasons, the raw received body (pretty-printed, inert text) and a Copy-as-curl command that never contains credentials.

**Independent Test**: Send a delivery and open its event as a source manager. The raw body is shown as text. The copied curl command contains `<REPLACE_WITH_SIGNATURE>`; after a fresh signature is filled in, it recreates the event. A Viewer gets no raw options, and `GET /events/<uid>/raw` returns 404 for them. Rejected deliveries appear in recent deliveries with a reason and no body (quickstart §3).

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] HTTP tests: `GET /sources/:uid/deliveries` lists accepted/ignored/rejected attempts without bodies; `GET /events/:eventUid/raw` returns body/headers/format/ingestUrl for Admin and 404 for a Viewer and for an unknown uid, in `pkg/tests/api/changeevents/raw_test.go`
- [X] T067 [P] [US3] Jest tests for `copyAsCurl` (placeholders for `X-Hub-Signature-256`, `X-Gitlab-Token`, `X-Grafana-Change-Signature`/`-Timestamp`, `X-Grafana-Change-Secret`; quoted heredoc; body containing `GRAFANA_CHANGE_EOF`-like text, quotes and `$()` cannot break out) in `public/app/features/change-events/event/copyAsCurl.test.ts`
- [X] T068 [P] [US3] RTL tests for `RawDeliveryView` (pretty-printed JSON, verbatim non-JSON, inert HTML) and `RecentDeliveries` in `public/app/features/change-events/event/RawDeliveryView.test.tsx` and `public/app/features/change-events/admin/RecentDeliveries.test.tsx`

### Implementation for User Story 3

- [X] T069 [US3] Add `GET /sources/:uid/deliveries?limit=` (`changesources:read`, returns `DeliveryDTO` per `data-model.md change_delivery.result` and `change_delivery.reason`) and `GET /events/:eventUid/raw` (requires `changesources:read` and `annotations:read` in the current org; 404 when either is missing, so existence is not leaked) in `pkg/services/changeevents/api.go`, backed by store reads in `pkg/services/changeevents/store_sql.go`
- [X] T070 [P] [US3] Add `listDeliveries` and `getRawDelivery` RTK Query endpoints in `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T071 [P] [US3] Implement `copyAsCurl(raw)` per contracts/management-api.md "Copy as curl" in `public/app/features/change-events/event/copyAsCurl.ts`
- [X] T072 [P] [US3] Implement `RawDeliveryView` (read-only code block, pretty-print when valid JSON) in `public/app/features/change-events/event/RawDeliveryView.tsx`
- [X] T073 [US3] Show "View raw delivery" and "Copy as curl" in `public/app/features/change-events/event/EventDetail.tsx` only when `rawAvailable` is true
- [X] T074 [US3] Implement `RecentDeliveries` (time, format, result, reason, HTTP status, verified) and add it to `public/app/features/change-events/admin/SourceDetailPage.tsx` from `public/app/features/change-events/admin/RecentDeliveries.tsx`

**Checkpoint**: Users can diagnose missing or mislabelled events themselves.

---

## Phase 6: User Story 4 - Quiet during deploys (Priority: P2)

**Goal**: With Quiet during deploys on, a verified `deploy.started` that has a `service` label opens a bounded, exact-match silence in each target org. The window is extended on repeat and expired on finish/fail.

**Independent Test**: Turn the setting on and send `deploy.started` X. A silence exists with the expected matchers, comment and end. Send started X again and its end moves. Send `deploy.finished` X and the silence is expired. With no `service` label, no silence is created and the event says why. With no `deploymentId`, a one-shot silence is created (quickstart §4).

### Tests for User Story 4 ⚠️

- [X] T075 [P] [US4] Table tests for `buildSilence` invariants (requires `service`, all matchers `=`, `change_*` excluded, `endsAt` set and within window ≤ 2 h, refuses unverified input, comment text, `createdBy`) in `pkg/services/changeevents/windows/silence_test.go`
- [X] T076 [P] [US4] Tests for the window state machine with a fake Alertmanager and `testing/synctest`: open, extend, reopen after manual expiry, close on finished/failed from the same source only, no-deploymentId one-shot, out-of-order finished/started, quiet off → nothing, Alertmanager error → retried until window length then `windowStatus=failed`, in `pkg/services/changeevents/windows/windows_test.go`
- [X] T077 [P] [US4] `TestIntegrationChangeEventsDeployWindows`: unique `(org_id, source_id, deployment_id)`, row reuse after closed/expired, cleanup marks expired rows, in `pkg/services/changeevents/windows/store_test.go`

### Implementation for User Story 4

- [X] T078 [P] [US4] Implement `buildSilence(event, source, window, now)` with the invariants from research R10 and data-model.md §6, bounded by `data-model.md change_source.window_minutes`, in `pkg/services/changeevents/windows/silence.go`
- [X] T079 [US4] Implement window open/extend/close logic on `notifier.MultiOrgAlertmanager` (`GetSilence`, `CreateSilence`, `UpdateSilence`, `DeleteSilence`) with transitions from data-model.md §6 on `data-model.md change_deploy_window.state` and `change_deploy_window.deployment_id`, plus an `EndOpenWindows(sourceID)` helper for US8, in `pkg/services/changeevents/windows/windows.go` and store methods in `pkg/services/changeevents/store_sql.go`
- [X] T080 [US4] Enqueue a `window` job after a successful `write` job when the source has `data-model.md change_source.quiet_during_deploys` on, the event is verified and its kind is `deploy.*`. Implement the job handler, which writes `windowStatus` (opened/extended/closed/skipped+reason/failed) back into the annotation `data`, in `pkg/services/changeevents/jobs_window.go` and the dispatcher in `pkg/services/changeevents/queue/worker.go`
- [X] T081 [US4] Add expired-window cleanup and the `deploy_windows_open` gauge refresh to the hourly cleanup loop (gauge on each worker tick) in `pkg/services/changeevents/cleanup.go`
- [X] T082 [US4] Accept and validate `quietDuringDeploys {enabled, windowMinutes}` on create/update (`data-model.md change_source.quiet_during_deploys`, `change_source.window_minutes`) in `pkg/services/changeevents/sources.go`
- [X] T083 [US4] Add the Quiet during deploys switch and window-length input to `public/app/features/change-events/admin/SourceEditPage.tsx`, and show window status on `public/app/features/change-events/event/EventDetail.tsx`

**Checkpoint**: Deploys silence matching alerts for a bounded time, and only when the user opted in.

---

## Phase 7: User Story 5 - One source, several tools (Priority: P2)

**Goal**: One source accepts every format, each authenticated with its own mechanism. URL-only Argo CD is an explicit, warned opt-in that produces "unverified" events which never control deploy windows.

**Independent Test**: Send a signed GitHub delivery and an Argo CD delivery with `X-Grafana-Change-Secret` to one source. Both are stored with the source's default labels and the correct format. An Argo CD delivery without the secret gets 401 when the opt-in is off and is accepted as `verified=false` when it is on. A body with an `app` object plus `X-GitHub-Event` but no GitHub signature gets 401 (quickstart §5).

### Tests for User Story 5 ⚠️

- [X] T084 [P] [US5] Extend `pkg/services/changeevents/formats/auth_test.go` with anti-downgrade cases (an `X-GitHub-Event` header always needs GitHub auth; `app` body + GitLab header needs a GitLab token; Argo CD without the secret gets `unverified_not_allowed` when the opt-in is off and `verified=false` when it is on; opt-in never applies to non-Argo CD formats)
- [X] T085 [P] [US5] HTTP test: GitHub + GitLab + Argo CD deliveries to one source carry identical default labels and the correct `format` on the delivery and event. An unverified Argo CD `deploy.started` with Quiet on creates no silence. File: `pkg/tests/api/changeevents/multiformat_test.go`

### Implementation for User Story 5

- [X] T086 [US5] Implement the URL-only branch for the argocd format only, gated by `data-model.md change_source.allow_unverified_argocd`, and propagate `data-model.md change_delivery.verified` / `ChangeEventData.verified` through the delivery row, job payload and annotation `data`. Files: `pkg/services/changeevents/formats/auth.go` and `pkg/services/changeevents/ingest/handler.go`
- [X] T087 [US5] Make sure unverified events never enqueue a `window` job and that `buildSilence` refuses them, in `pkg/services/changeevents/jobs_write.go` and `pkg/services/changeevents/windows/silence.go`
- [X] T088 [US5] Accept `allowUnverifiedArgoCD` on create/update in `pkg/services/changeevents/sources.go`, and add the opt-in switch with the "anyone holding the ingest URL can post markers" warning to `public/app/features/change-events/admin/SourceEditPage.tsx` and a multi-tool note to `public/app/features/change-events/admin/SetupInstructions.tsx`

**Checkpoint**: Several tools share one source safely.

---

## Phase 8: User Story 6 - Commit and PR context (Priority: P2)

**Goal**: Commits are enriched with title, author, diff size and PR/MR from github.com, gitlab.com and allow-listed hosts only. SSRF protections, a 24 h cache and a 20-commit cap apply, and enrichment never blocks the event.

**Independent Test**: With a token and an extra enterprise host configured, events for commits on github.com and on the listed host are enriched. A commit on an unlisted or private host makes no request and shows "host not allowed for enrichment". The same SHA in 10 events causes one outbound call. 50 commits → 20 enriched. `enrichment_enabled=false` → no calls (quickstart §6).

### Tests for User Story 6 ⚠️

- [X] T089 [P] [US6] Table tests for the allowed-host resolver and API-base derivation (github.com, gitlab.com, listed `scheme://host:port` → `/api/v3` or `/api/v4` by source type, Generic/Argo CD try GitLab then GitHub, unlisted → blocked) in `pkg/services/changeevents/enrich/hosts_test.go`
- [X] T090 [P] [US6] SSRF tests with local listeners: loopback/private/link-local blocked at dial time unless listed, DNS-rebinding style resolution blocked, redirect to an unlisted host refused, token never sent to an unlisted host, 10 s timeout via `testing/synctest`, in `pkg/services/changeevents/enrich/client_test.go`
- [X] T091 [P] [US6] Tests for error-reason sanitising (≤2 KB, printable only, redaction of `gh[pousr]_…`, `glpat-…`, `Bearer …` and the source token) in `pkg/services/changeevents/enrich/redact_test.go`
- [X] T092 [P] [US6] Tests for GitHub/GitLab provider clients against `httptest` fixtures (commit, PRs/MRs for commit, 404 reason) and the 20-commit cap with `skippedCommits`, in `pkg/services/changeevents/enrich/providers_test.go`
- [X] T093 [P] [US6] `TestIntegrationChangeEventsEnrichmentCache`: one provider call for ten events with the same `(api_base, repo, sha, token_fp)`, no reuse across different token fingerprints, expiry after 24 h, in `pkg/services/changeevents/enrich/cache_test.go`

### Implementation for User Story 6

- [X] T094 [P] [US6] Implement the allowed-host resolver and API-base derivation from `data-model.md change_source.enrichment_hosts` and source type per research R11 in `pkg/services/changeevents/enrich/hosts.go`
- [X] T095 [P] [US6] Implement the guarded HTTP client in `pkg/services/changeevents/enrich/client.go`: built from `httpclient.Provider` (instance proxy/TLS), with a `net.Dialer.Control` that rejects private/loopback/link-local/unspecified IPs unless the host is listed, a `CheckRedirect` limited to the allowed set, a 10 s timeout, a 1 MiB response cap and `enrichment_requests_total` metrics
- [X] T096 [P] [US6] Implement reason sanitising and redaction in `pkg/services/changeevents/enrich/redact.go`
- [X] T097 [P] [US6] Implement minimal GitHub and GitLab REST clients (commit title/author/additions/deletions, associated PR/MR number/title/url) in `pkg/services/changeevents/enrich/github.go` and `pkg/services/changeevents/enrich/gitlab.go`
- [X] T098 [US6] Implement the enrichment cache keyed by `data-model.md change_enrichment_cache.token_fp` (HMAC of the token with the instance secret key) and expiring per `data-model.md change_enrichment_cache.expires_at`, plus cleanup of expired rows, in `pkg/services/changeevents/enrich/cache.go` and `pkg/services/changeevents/cleanup.go`
- [X] T099 [US6] Implement the `enrich` job in `pkg/services/changeevents/jobs_enrich.go`. Enqueue one job per delivery only when `enrichment_enabled` is on and commits exist. Enrich at most 20 commits, then update `data.changeEvent.enrichment` (`data-model.md ChangeEventData.enrichment`) and the summary text on the annotation in every org written for that delivery. A failure never affects the event. Register the job in `pkg/services/changeevents/queue/worker.go`
- [X] T100 [US6] Add `PUT /sources/:uid/enrichment-token` (encrypt, set/clear, never returned) and `enrichmentHosts` validation per `data-model.md change_source.enrichment_hosts` and `change_source.enrichment_token_encrypted` in `pkg/services/changeevents/api.go` and `pkg/services/changeevents/sources.go`
- [X] T101 [US6] Add the enrichment token field (write-only, "set" indicator, clear button) and allowed-hosts list editor to `public/app/features/change-events/admin/SourceEditPage.tsx`, with the `setEnrichmentToken` endpoint in `public/app/features/change-events/api/changeEventsApi.ts`

**Checkpoint**: Events carry commit and PR context without SSRF risk.

---

## Phase 9: User Story 7 - One source, many orgs (Priority: P3)

**Goal**: A source posts events (and deploy windows) to its owning org plus "Also post to" orgs, which must be authorised per org at save time. Fan-out does not depend on the creator. Target-org admins can see and revoke incoming postings.

**Independent Test**: As a writer in orgs A, B and C, create a source in A that also posts to B and C. A delivery lands in all three. Removing the creator does not stop fan-out. C's admin revokes and C stops receiving. A user who is a writer in B only gets 403 naming C (quickstart §5).

### Tests for User Story 7 ⚠️

- [X] T102 [P] [US7] HTTP tests in `pkg/tests/api/changeevents/multiorg_test.go`. Cover: the permitted-targets list, 403 naming the offending org when one is added without write there, existing orgs the actor did not add are kept, fan-out to all targets with identical labels, fan-out continues after the creator is deleted, the incoming list, and revocation that takes effect on the next delivery
- [X] T103 [P] [US7] `TestIntegrationChangeEventsFanOut`: target list re-read per delivery, a deleted target org skipped and reported in `targetErrors`, one job per org, in `pkg/services/changeevents/ingest/fanout_test.go`
- [X] T104 [P] [US7] RTL tests for the Also post to picker and `IncomingPage` in `public/app/features/change-events/admin/AlsoPostToPicker.test.tsx` and `public/app/features/change-events/admin/IncomingPage.test.tsx`

### Implementation for User Story 7

- [X] T105 [US7] Add store methods for `change_source_target` (list by source, list by target org with owning org name and `data-model.md change_source.last_delivery_at`, add with `data-model.md change_source_target.added_by`, remove one org) in `pkg/services/changeevents/store_sql.go`
- [X] T106 [US7] Implement the `alsoPostTo` diff on create/update. Reject the owning org per `data-model.md change_source_target.org_id`, check `changesources:write` for each **added** org with `accesscontrol.Service.SearchUserPermissions` (403 naming the org), keep existing orgs and let removals pass, and expose `alsoPostTo` with status in the DTO. File: `pkg/services/changeevents/sources.go`
- [X] T107 [US7] Extend `resolveTargetOrgs` to return the owning org plus the current target list, re-read on each delivery (FR-048). Skip deleted orgs and record them as `targetErrors` on the source. Update `last_delivery_at`. Files: `pkg/services/changeevents/ingest/handler.go` and `pkg/services/changeevents/ingest/fanout.go`
- [X] T108 [US7] Add `GET /orgs/permitted-targets`, `GET /incoming` and `DELETE /incoming/:sourceUID` (removes only the current org) in `pkg/services/changeevents/api.go`
- [X] T109 [P] [US7] Add `getPermittedTargets`, `listIncoming`, `revokeIncoming` RTK Query endpoints in `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T110 [US7] Implement `AlsoPostToPicker` (lists only permitted orgs, shows existing non-permitted orgs read-only) and add it to `SourceEditPage`, with per-target status on `SourceDetailPage`, in `public/app/features/change-events/admin/AlsoPostToPicker.tsx`
- [X] T111 [US7] Implement `IncomingPage` ("Incoming from other orgs": source name, owning org, last delivery, remove action gated by `ChangeSourcesWrite`) in `public/app/features/change-events/admin/IncomingPage.tsx`

**Checkpoint**: Multi-org fan-out works with server-side authorisation.

---

## Phase 10: User Story 8 - Disable, delete, restore and rotate (Priority: P3)

**Goal**: Lifecycle and leak response. Disable/delete answers 410 from the next delivery on. Restore within the retention period brings back everything. Purge removes the source after retention. Rotation keeps the previous secret for 24 h unless revoked.

**Independent Test**: Disable → 410; delete → 410, nothing written; restore → accepted with the same URL and secret; rotate → old and new secrets both accepted within 24 h and old rejected after; revoke → old rejected immediately (quickstart §7).

### Tests for User Story 8 ⚠️

- [X] T112 [P] [US8] Tests for rotation overlap with `testing/synctest` (previous secret accepted until `data-model.md change_source.previous_secret_expires` for every format, rejected after, revoke clears it immediately and invalidates the secret cache) in `pkg/services/changeevents/rotation_test.go`
- [X] T113 [P] [US8] HTTP + integration tests in `pkg/tests/api/changeevents/lifecycle_test.go`. Cover: disable/enable, delete → 410, restore to the pre-delete state with past events intact, 409 when the name was taken meanwhile, purge after retention removes the source and its secrets but keeps the annotations, and `endOpenWindows` expiring open silences

### Implementation for User Story 8

- [X] T114 [US8] Implement `Disable`, `Enable`, `Delete` (records `deleted_at` and `data-model.md change_source.disabled_before_delete`) and `Restore` (back to the pre-delete state, name-conflict check) with the transitions on `data-model.md change_source.state` from data-model.md §1, and an optional `endOpenWindows` that calls `windows.EndOpenWindows` (no-op if US4 is absent, D7). File: `pkg/services/changeevents/lifecycle.go`
- [X] T115 [US8] Implement `RotateSecret(revokePrevious)` (new secret, previous secret kept per `data-model.md change_source.previous_secret_encrypted` and `change_source.previous_secret_expires`, cache invalidation) in `pkg/services/changeevents/lifecycle.go`, and pass the current + still-valid previous secret as candidates in `pkg/services/changeevents/ingest/handler.go`
- [X] T116 [US8] Implement the hourly purge under `serverlock` (deleted sources older than `deleted_retention_days`, cascading the tables listed in data-model.md §1 "Purge", annotations kept) plus pruning of done jobs older than 24 h and expired dedup rows, in `pkg/services/changeevents/cleanup.go`
- [X] T117 [US8] Add `POST /sources/:uid/disable`, `POST /sources/:uid/enable`, `DELETE /sources/:uid`, `POST /sources/:uid/restore`, `POST /sources/:uid/rotate-secret` with `updated_by` recording, in `pkg/services/changeevents/api.go`
- [X] T118 [P] [US8] Add `disableSource`, `enableSource`, `deleteSource`, `restoreSource`, `rotateSecret` RTK Query endpoints in `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T119 [US8] Add disable/enable/delete actions (confirm modal with "also end open deploy windows"), "Rotate secret" and "Rotate now and revoke previous" with one-time secret reveal to `public/app/features/change-events/admin/SourceDetailPage.tsx`
- [X] T120 [US8] Implement `RecentlyDeletedPage` (deleted sources, days left, restore) in `public/app/features/change-events/admin/RecentlyDeletedPage.tsx`

**Checkpoint**: Full lifecycle, including leak response.

---

## Phase 11: User Story 9 - Manage sources as code (Priority: P3)

**Goal**: File provisioning for any org, read-only provisioned sources, the source limit per org, and fixed roles usable by non-admins. The REST contract stays stable for the Terraform provider.

**Independent Test**: Provision a source from YAML for org 3 and restart. It is marked provisioned and `PUT` returns 403. An Editor with `fixed:changesources:writer` can create, update, rotate, delete and restore; without it they get 403. Creating past `max_sources_per_org` returns 422 with the limit (quickstart §7).

### Tests for User Story 9 ⚠️

- [X] T121 [P] [US9] Tests for the provisioning reader and apply (env/file interpolation, missing `secureSettings.secret` → error for that entry, update in place by `(orgId, name)` or `uid`, `deleteChangeSources`, `alsoPostTo` exempt from the per-org check, limit logged) in `pkg/services/provisioning/changesources/changesources_test.go` with fixtures under `pkg/services/provisioning/changesources/testdata/`
- [X] T122 [P] [US9] HTTP tests: provisioned source → 403 on update/delete/rotate with an explanation; Editor with/without the writer role; 422 at `max_sources_per_org` with the limit in the message and 0 = unlimited, in `pkg/tests/api/changeevents/rbac_test.go`

### Implementation for User Story 9

- [X] T123 [US9] Enforce the source limit from `data-model.md change_source` validation (count of non-deleted rows vs `max_sources_per_org`, 0 = unlimited; 422 stating the limit) and read-only provisioned sources (`data-model.md change_source.provisioned` → 403 on API update/delete/rotate/disable/enable/token) in `pkg/services/changeevents/sources.go` and `pkg/services/changeevents/lifecycle.go`
- [X] T124 [US9] Implement the provisioner reading `conf/provisioning/change_sources/*.yaml` per contracts/provisioning-config-metrics.md (with `values` interpolation, the provisioned UID per `data-model.md change_source.uid` with the ≥16-char rule when supplied, `created_by=0`) in `pkg/services/provisioning/changesources/changesources.go`, and call it from `pkg/services/provisioning/provisioning.go`
- [X] T125 [P] [US9] Add a commented sample provisioning file `conf/provisioning/change_sources/sample.yaml` matching contracts/provisioning-config-metrics.md
- [X] T126 [US9] Show a "Provisioned" badge and disable edit/lifecycle actions with an explanation in `public/app/features/change-events/admin/SourcesListPage.tsx` and `public/app/features/change-events/admin/SourceDetailPage.tsx`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Generated artefacts, docs, E2E, hardening and final validation

- [X] T127 [P] Run `make swagger-gen` after the swagger annotations in `pkg/services/changeevents/api.go` and commit the regenerated `public/api-merged.json` / `public/openapi3.json`
- [X] T128 [P] Run `make i18n-extract` for all new frontend strings (all user-visible text uses `@grafana/i18n` `t()`/`<Trans>`) and commit `public/locales/en-US/grafana.json`
- [X] T129 [P] Write the E2E spec in `e2e-playwright/various-suite/change-events.spec.ts`: create a source, send a Generic test event, see the marker and drawer entry on a dashboard with `$service`, open the event detail, and check that raw/curl are shown for Admin only
- [X] T130 [P] Toggle-off tests: ingest and management routes 404, worker idles, existing change annotations still returned by `/api/annotations?tags=change` (FR-058, research R17), in `pkg/tests/api/changeevents/toggle_test.go`
- [X] T131 [P] Log/secret hygiene test that captures the `changeevents` logger during ingest, rotation and enrichment and asserts no `gce_`, `sha256=`, tokens or bodies appear (FR-056, SC-006), in `pkg/services/changeevents/ingest/logging_test.go`
- [X] T132 [P] Write user docs following `docs/AGENTS.md` (D8): overview, per-tool setup (GitHub, GitLab, Argo CD secret header template, Generic signing), Quiet during deploys, enrichment hosts, multi-org, lifecycle, provisioning, `[change_events]` settings, API reference, under `docs/sources/setup-grafana/configure-grafana/change-events/`
- [X] T133 Review the metrics in `pkg/services/changeevents/metrics.go` against `contribute/backend/instrumentation.md` (registration, bounded labels, no per-source labels) and check that comments in new code explain only "why" and contain no links (plan gate G9)
- [X] T134 Run `make lint-go`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write` over the new and changed files, and fix any findings
- [X] T135 Run the automated checks and manual scenarios in `specs/001-change-events/quickstart.md` (HTTP tests from `pkg/tests/api/changeevents/` per D5) and record any deviations
- [X] T136 Split the work into the PRs from plan.md (PR-B1..B4 backend, PR-F1..F3 frontend), show the human a summary of changes and wait for explicit approval before any `git push` (AGENTS.md "Human Review Gates")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. T012 (human golden-file step) blocks merging but not local development
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational. Needs change annotations to exist: seed them through the store in tests, or build after US1 for manual checks
- **US3 (Phase 5)**: depends on US1 (delivery rows and `change_event` raw rows come from the ingest/write path); the UI part also uses US2's `EventDetail`
- **US4 (Phase 6)**: depends on US1 (write job, queue)
- **US5 (Phase 7)**: depends on US1 (formats/auth); T087 also touches US4's `buildSilence` if US4 is done
- **US6 (Phase 8)**: depends on US1 (queue, write job); UI display is in US2's `EventDetail`
- **US7 (Phase 9)**: depends on US1 (`resolveTargetOrgs`); windows fan out automatically if US4 is done
- **US8 (Phase 10)**: depends on US1; `endOpenWindows` is fully useful only with US4 (D7)
- **US9 (Phase 11)**: depends on US1 (source service)
- **Polish (Phase 12)**: depends on all desired stories

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 (P1, MVP with US1)
                              ├─▶ US3 (uses US2 EventDetail for UI)
                              ├─▶ US4 ─┐
                              ├─▶ US5 ◀┘ (silence guard if US4 present)
                              ├─▶ US6
                              ├─▶ US7
                              ├─▶ US8 (endOpenWindows uses US4)
                              └─▶ US9
                                          all ─▶ Polish
```

### Within Each User Story

- Tests first (they should fail), then models/store, then services/jobs, then handlers, then UI
- Backend and frontend tasks of the same story go in separate PRs (AGENTS.md)
- Several tasks edit the same shared files (`api.go`, `sources.go`, `store_sql.go`, `changeEventsApi.ts`, `SourceEditPage.tsx`, `SourceDetailPage.tsx`, `EventDetail.tsx`) and are not marked [P] with each other

### Parallel Opportunities

- Setup: T002–T006 in parallel after T001
- Foundational: T008, T009, T010, T013, T014, T015, T016, T019, T020 in parallel after T007; T021 after T011/T013
- US1: tests T022–T029 in parallel; format files T030–T035 and T036–T037 in parallel; T044/T045 in parallel with backend work
- After US1, US4, US6, US7, US8 and US9 backend work can proceed in parallel by different developers (they touch different sub-packages, but coordinate edits to `api.go`/`sources.go`)
- US6: T094–T097 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Table tests for format detection order in pkg/services/changeevents/formats/detect_test.go"
Task: "Table tests for authentication of all four formats in pkg/services/changeevents/formats/auth_test.go"
Task: "Mapping tests in pkg/services/changeevents/formats/mapping_test.go"
Task: "Ingest handler status ladder tests in pkg/services/changeevents/ingest/handler_test.go"
Task: "TestIntegrationChangeEventsQueue in pkg/services/changeevents/queue/worker_test.go"

# Launch all format implementations together:
Task: "Format detection in pkg/services/changeevents/formats/detect.go"
Task: "Authenticators in pkg/services/changeevents/formats/auth.go"
Task: "GitHub mapping in pkg/services/changeevents/formats/github.go"
Task: "GitLab mapping in pkg/services/changeevents/formats/gitlab.go"
Task: "Argo CD mapping in pkg/services/changeevents/formats/argocd.go"
Task: "Generic parsing in pkg/services/changeevents/formats/generic.go"
```

## Parallel Example: User Story 2

```bash
Task: "Timeline HTTP test in pkg/tests/api/changeevents/timeline_test.go"
Task: "Changes annotation jest test in public/app/plugins/datasource/grafana/changesAnnotation.test.ts"
Task: "ChangesDrawer/EventDetail RTL tests in public/app/features/change-events/drawer/ and event/"
Task: "Client utils in public/app/features/change-events/utils/"
Task: "EventDetail in public/app/features/change-events/event/EventDetail.tsx"
```

## Parallel Example: User Story 6

```bash
Task: "Allowed-host resolver in pkg/services/changeevents/enrich/hosts.go"
Task: "Guarded HTTP client in pkg/services/changeevents/enrich/client.go"
Task: "Redaction in pkg/services/changeevents/enrich/redact.go"
Task: "GitHub/GitLab clients in pkg/services/changeevents/enrich/github.go and gitlab.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Phase 1 Setup → Phase 2 Foundational (including the human golden-file step T012)
2. Phase 3 US1 → **validate**: signed deliveries of all formats appear via `/api/annotations?tags=change`
3. Phase 4 US2 → **validate**: markers, drawer, Explore, rule panel; Viewer permissions
4. Ship behind `changeEvents` (backend PR-B1/B2 first, then frontend PR-F1/F2)

### Incremental Delivery

1. US3 troubleshooting (biggest support-ticket reducer from the private beta)
2. US4 Quiet during deploys (PR-B3) and US5 multi-tool hardening
3. US6 enrichment (PR-B4)
4. US7 multi-org, US8 lifecycle, US9 as-code (GA quality)
5. Polish: swagger, i18n, docs, E2E, quickstart validation

### Parallel Team Strategy

After Foundational + US1: Developer A takes US2 + US3 frontend; Developer B takes US4 + US5; Developer C takes US6; Developer D takes US7–US9. Coordinate on the shared files listed above.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Time-dependent logic (rotation overlap, Generic timestamp window, backoff, window expiry, enrichment timeout) uses an injectable clock and `testing/synctest`, with no sleeps
- `TestIntegration*` only for tests that need the SQL matrix (store, queue claiming, dedup, fan-out, purge, cache)
- Never edit `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` as an agent (T012)
- Never log or return secrets, signatures, tokens or bodies (except the one-time secret in create/rotate responses)
- No `git push` without explicit human approval

## Implementation notes

Recorded during `/speckit-implement`, which ran without anyone available to answer questions:

- **T012**: Left open on purpose. It is a human step. `TestOSSMigrationIDsGolden` fails until a human runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden` and commits `migration_ids.txt`.
- **T005**: No `index.ts` barrel was added because the repository's ESLint rules ban barrel files. Modules are imported directly.
- **T010**: No uid scope resolver was added. The fixed roles grant `changesources:*`, and uid scopes are checked directly. The `changesources` kind is registered in `pkg/services/accesscontrol/permreg/permreg.go`; without that, the server does not start.
- **T021 / T103 / T112**: `TestIntegrationChangeEventsStore` lives in `store_sql_test.go`, and the secret cache tests live in `secrets_test.go`. `TestIntegrationChangeEventsFanOut` needs the full service (job fan-out, `targetErrors`), so it lives in `pkg/services/changeevents/service_test.go`. `ingest/fanout_test.go` holds the unit tests for `ResolveTargetOrgs`. The rotation tests live in `rotation_test.go`.
- **T113**: The unique `(org_id, name)` index also covers deleted sources, so another source cannot take the name of a deleted source. The 409 on restore therefore only guards against direct database changes.
- **T122**: The "Editor with the writer role" subtest skips in OSS because the user role-assignment API is Enterprise-only.
- **T124**: Change source provisioning errors are logged per entry and do not stop Grafana from starting. When a provisioned secret changes, the previous secret keeps working for the normal 24 h overlap.
- **T127**: Change event types use unique swagger model names (`ChangeWindowStatus`, `ChangeEnrichment`, `ChangeKind`, …) so existing definitions are not renamed. The regenerated specs only add definitions and paths.
- **T129**: The Playwright spec is written but was not run in this environment.
- **T135**: Go unit and integration tests, the HTTP tests in `pkg/tests/api/changeevents/`, the change-events Jest suites, typecheck and lint pass. To start the HTTP test server, the ignored `node_modules` folders under `public/app/plugins/datasource/{graphite,grafana-testdata-datasource}` had to be moved aside temporarily, because the plugin loader rejects their symlinks. They were put back afterwards.
- **T136**: Nothing was committed or pushed. The proposed PR split is in the completion report.


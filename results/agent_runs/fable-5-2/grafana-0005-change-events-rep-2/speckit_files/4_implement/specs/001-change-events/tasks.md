---

description: "Task list for the Change Events feature"
---

# Tasks: Change Events

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's Constitution Check makes "tests for new functionality" a gate and its Security design table names a proving test for every rule, so each story carries test tasks. Go tests use `testing/synctest` for anything time-dependent and `TestIntegration*` only for tests that need the database matrix; frontend tests follow the `frontend-testing-strategy` skill.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Every task names the file(s) it touches

## Path Conventions

- Backend: `pkg/services/changeevents/` (new), plus the existing files listed in plan.md
- Frontend: `public/app/features/change-events/` (new), plus the existing files listed in plan.md
- Tests sit beside the code they cover (`*_test.go`, `*.test.tsx`)
- Design documents are referred to by file name: `data-model.md`, `research.md` (R1–R17), `contracts/*.md`, `quickstart.md`, all in `specs/001-change-events/`
- Field constraints are **not** repeated in tasks. A reference such as `change_source.name` means "the definition of that column, and the validation rules for it, in `data-model.md`"

## Decisions made while generating these tasks

Nobody was available to answer questions; these choices were made here and can be revisited.

1. **Story order**: US1 and US2 (P1) come first. Among the three P2 stories, US5 (lifecycle) is placed before US3 and US4, because plan.md's delivery sequence puts source update and lifecycle in step 1 and both US3 and US4 add fields to the update path and hooks to disable/delete. P3 stories keep spec order.
2. **Backend and frontend ship as separate PRs** (AGENTS.md). Each story therefore has a "Backend" and a "Frontend" block; the story is complete when both are merged, and every backend block is independently testable through the HTTP API.
3. **Argo CD ingest route belongs to US1** (US1's independent test covers every format). US6 covers what is specific to several formats on one source: adding/removing `argocd` on an existing source and regenerating the Argo CD URL.
4. **Gap in the design documents, filled in T060**: FR-032 requires the Changes annotation to be on by default for dashboards or folders linked to a source, but no contract lets a dashboard reader learn that a dashboard is linked (source reads need `changesources:read`). T060 adds one read-only route returning only linked dashboard and folder UIDs. This route is not in `contracts/read-api.md` and should be confirmed or replaced in review.
5. **File names not fixed by plan.md** (test files, `pkg/services/ngalert/notifier/system_silences.go`, `pkg/services/provisioning/changesources/*.go`, docs pages) were chosen to match neighbouring code.
6. **No `git push`** is part of any task; AGENTS.md requires human approval first.

---

## Decisions made while implementing these tasks

Nobody was available to answer questions; these choices were made during `/speckit-implement` and can be revisited.

1. **Composition root**: the root package `pkg/services/changeevents` wires the sub-packages (`formats`, `enrichment`, `ingest`, `deploywindow`, `worker`) and implements the interfaces they declare; sub-packages never import the root, which avoids import cycles.
2. **T092 file name**: the worker deploy-window tests are in `worker/worker_deploywindows_test.go`. Go treats a `_windows_test.go` suffix as a Windows-only build constraint, so the original name would never run in CI.
3. **T101 Silences link**: a silence carries no event UID, so the link in the Silences list goes to the source's timeline (`/admin/change-events?tab=timeline&sourceUid=<uid>`), built from the pattern-checked source UID in `createdBy`.
4. **Frontend toggle check** uses the OpenFeature client (`getFeatureFlagClient().getBooleanValue(FlagKeys.ChangeEvents, false)`) because lint forbids reading `config.featureToggles` in new code.
5. **API additions beyond the contracts**: `SourceDTO.purgeAt` (when a deleted source is removed for good), error bodies of the form `{message, code?, field?}`, and the linked-resources route from decision 4 above.
6. **Test events skip enrichment**, so Send test event never makes an outgoing request.
7. **Name uniqueness** is enforced inside the store transaction, not by the unique index, because a unique index that includes a nullable `deleted_at` does not stop duplicates on every database.
8. **T118–T121 provisioning**: a file states the whole source, so omitted sections (`defaultLabels`, `quietDuringDeploys`, `enrichmentHosts`, `alsoPostTo`) reset to empty/off and `acceptedFormats` defaults to the source type. All files are parsed before anything is written. A missing `changesources` directory is not an error. A reload route `POST /api/admin/provisioning/change-sources/reload` (scope `provisioners:change-sources`) was added next to the existing ones.
9. **"Never re-add the default Changes annotation"** after a user removes it is remembered per browser (local storage), not per dashboard on the server.
10. **Store and API tests** that use the SQL store are named `TestIntegration*` with the short-mode guard, per the backend testing guidelines; service-level tests that only make sense on SQLite have ordinary names and skip on other databases.
11. **T128 result**: acknowledging one delivery takes about 28–37 µs with an in-memory queue (database enqueue excluded), against the 20 ms per delivery that 50 deliveries/s allows.
12. **T131**: the Playwright journey is written but was not run in this environment (no browser run was made).
13. **T133**: scenarios 1 and 4–8, the enrichment host guard of scenario 3, the observability check and the toggle-off check were run through the HTTP API against a locally built server. Not run: the browser steps of scenario 2 (covered by Jest tests only) and enrichment against a real GitHub repository.
14. **T134**: PR summaries are given in the implementation report; nothing was committed or pushed.
15. **Known limitations left as they are**: with an outgoing proxy configured, the enrichment dial guard checks the proxy address; an event whose enrichment is interrupted by a restart stays `pending`; a `deploy.started` delivery reprocessed after a lease expiry extends its silence again (no duplicate annotation); the four metric families are registered even when the toggle is off.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The toggle and settings everything else is gated on

- [X] T001 Add the `changeEvents` feature toggle (public preview, expression `false`, frontend enabled, owner per research.md O8) in `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` and commit the generated files
- [X] T002 [P] Add the `[change_events]` section from `contracts/provisioning-and-config.md` to `conf/defaults.ini` and `conf/sample.ini`, parse it in new `pkg/setting/setting_change_events.go` (called from `pkg/setting/setting.go`), with a unit test in `pkg/setting/setting_change_events_test.go`
- [X] T003 [P] Add the `changesources:read` and `changesources:write` action constants to `public/app/types/accessControl.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, types, permissions, credential handling and the service skeleton every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create `pkg/services/sqlstore/migrations/change_events_mig.go` and register it in `pkg/services/sqlstore/migrations/migrations.go`, with the source-side tables and their indexes exactly as defined in `data-model.md`: `change_source.id`, `change_source.org_id`, `change_source.uid`, `change_source.name`, `change_source.type`, `change_source.accepted_formats`, `change_source.default_labels`, `change_source.linked_dashboards`, `change_source.state`, `change_source.state_before_delete`, `change_source.deleted_at`, `change_source.secure_signing_secret`, `change_source.secure_prev_signing_secret`, `change_source.prev_signing_secret_expires`, `change_source.secure_argocd_token`, `change_source.secure_prev_argocd_token`, `change_source.prev_argocd_token_expires`, `change_source.secure_enrichment_token`, `change_source.quiet_enabled`, `change_source.quiet_window_seconds`, `change_source.provenance`, `change_source.version`, `change_source.created`, `change_source.updated`, `change_source.created_by`, `change_source.updated_by`; `change_source_enrichment_host.id`, `change_source_enrichment_host.source_id`, `change_source_enrichment_host.scheme`, `change_source_enrichment_host.host`, `change_source_enrichment_host.port`, `change_source_enrichment_host.provider`, `change_source_enrichment_host.allow_insecure`; `change_source_target.source_id`, `change_source_target.org_id`, `change_source_target.added_by`, `change_source_target.created`
- [X] T005 Add the event-side tables and their indexes to `pkg/services/sqlstore/migrations/change_events_mig.go`, exactly as defined in `data-model.md`: `change_delivery.id`, `change_delivery.source_id`, `change_delivery.event_uid`, `change_delivery.format`, `change_delivery.dedupe_key`, `change_delivery.is_test`, `change_delivery.headers`, `change_delivery.body`, `change_delivery.received_at`, `change_delivery.status`, `change_delivery.attempts`, `change_delivery.claimed_until`; `change_event.id`, `change_event.uid`, `change_event.owner_org_id`, `change_event.source_id`, `change_event.source_uid`, `change_event.format`, `change_event.kind`, `change_event.deployment_id`, `change_event.event_time`, `change_event.received_at`, `change_event.is_test`, `change_event.raw_headers`, `change_event.raw_body`, `change_event.enrichment_status`, `change_event.enrichment_error`, `change_event.window_note`; `change_event_target.event_id`, `change_event_target.org_id`, `change_event_target.annotation_id`; `change_deploy_window.id`, `change_deploy_window.org_id`, `change_deploy_window.source_id`, `change_deploy_window.deployment_id`, `change_deploy_window.silence_id`, `change_deploy_window.opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.closed_at`, `change_deploy_window.last_event_time` (depends on T004, same file)
- [X] T006 [P] Create `pkg/services/changeevents/models.go`: the `Source` model and enums for `change_source.type`, `change_source.accepted_formats`, `change_source.state` and `change_source.provenance` (values from `data-model.md`), event kinds (FR-025), commands, typed errors mapped to the statuses in `contracts/management-api.md`, and **separate Go types** for the read representation (no secret fields) and the create/rotate response (credentials) per research.md R5
- [X] T007 [P] Create `pkg/services/changeevents/accesscontrol.go`: actions, fixed roles `fixed:changesources:reader` / `fixed:changesources:writer` granted to Admin, and evaluators, per research.md R14 and `contracts/management-api.md` (Permissions)
- [X] T008 [P] Create `pkg/services/changeevents/metrics.go` with the four metric families and bounded label enums from `contracts/provisioning-and-config.md` (Metrics), registered once on the injected registerer per `contribute/backend/instrumentation.md`
- [X] T009 Create `pkg/services/changeevents/credentials.go` and `pkg/services/changeevents/credentials_test.go`: server-side generation of source UID, signing secret and Argo CD token, encryption/decryption through `secrets.Service` outside DB transactions, and constant-time verification that always evaluates current and previous credential (research.md R4, R5); stores into `change_source.secure_signing_secret` and `change_source.secure_argocd_token` (`data-model.md`). Test under `testing/synctest` that a previous credential stops verifying at `change_source.prev_signing_secret_expires`
- [X] T010 Create `pkg/services/changeevents/store.go` with source insert, get by `(org_id, uid)`, get by UID for ingest, list by org and state, and count of non-deleted sources per org; parameterised queries through the session API only; every management query keyed by `change_source.org_id` and `change_source.uid` (`data-model.md`) (depends on T004, T006)
- [X] T011 [P] Add `pkg/services/changeevents/store_test.go` (`TestIntegration*`): round trip of a source, a UID from another org is not found, uniqueness of `change_source.uid` and `change_source.name` as defined in `data-model.md`, and hostile names/labels stored and returned verbatim (depends on T010)
- [X] T012 Create `pkg/services/changeevents/changeevents.go`: `Service` interface, `ProvideService`, a route middleware answering 404 for every feature route when `changeEvents` is off, empty route groups for `/api/change-sources` and `/api/change-events`, and `DeclareFixedRoles`; add the providers to `pkg/server/wire.go` and run `make gen-go` (depends on T006–T010)
- [X] T013 [P] Create fakes for other packages' tests in `pkg/services/changeevents/changeeventstest/fake.go` (fake `Service`, fake silencer, fake annotations repository wrapper)
- [X] T014 [P] Create `public/app/features/change-events/types.ts` mirroring the JSON shapes in `contracts/management-api.md` and `contracts/read-api.md`
- [X] T015 [P] Create the RTK Query slice skeleton in `public/app/features/change-events/api/changeEventsApi.ts` and register it the same way a neighbouring feature API slice is registered in the store (depends on T014)
- [X] T016 [P] Create `public/app/features/change-events/hooks/usePermissions.ts` (can read sources, can write sources, toggle on) with `usePermissions.test.ts` (depends on T003)

**Checkpoint**: Migrations run on SQLite/MySQL/PostgreSQL, the server starts with the toggle on and off, feature routes answer 404 when off

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source, receives its ingest URL and secret once, and authenticated deliveries in any of the four formats are recorded as change events; everything else is rejected without trace.

**Independent Test**: `quickstart.md` scenario 1 — create a source, send a correctly signed sample delivery per format and see each as an annotation tagged `change` (`GET /api/annotations?tags=change`); send wrongly signed, unsigned, wrong-format, oversized and repeated deliveries and confirm the stated status and that nothing new is recorded; toggle off → 404 everywhere.

### Tests for User Story 1 (backend)

- [X] T017 [P] [US1] Mapper tests with one sample payload per row of the "Tool event mapping" table in `contracts/ingest-api.md`, plus an unsupported event per format (→ drop), in `pkg/services/changeevents/formats/github_test.go`, `gitlab_test.go`, `argocd_test.go`, `generic_test.go` and `pkg/services/changeevents/formats/testdata/`
- [X] T018 [P] [US1] Label tests in `pkg/services/changeevents/formats/labels_test.go`: default labels overlaid by delivery labels (spec US1 scenario 7), reserved `change_` keys dropped, limits of `change_source.default_labels` in `data-model.md` applied to the merged set, non-http(s) links removed, control characters stripped
- [X] T019 [P] [US1] Authentication tests in `pkg/services/changeevents/ingest/auth_test.go`: every format × {valid, missing, wrong, other format's material}; Generic timestamp window under `testing/synctest`; current and previous credential both evaluated
- [X] T020 [P] [US1] Limiter tests in `pkg/services/changeevents/ingest/limiter_test.go` under `testing/synctest`: per-source limit from settings, failed-authentication throttle applied before any HMAC, LRUs bounded, no limiter created for unknown UIDs
- [X] T021 [P] [US1] Handler table test in `pkg/services/changeevents/ingest/handler_test.go` covering every row of the "Responses" table in `contracts/ingest-api.md` and the fixed check order of research.md R4; for every non-202-accepted case assert no queue row, no annotation call, no silence call and no HTTP call; Argo CD-shaped unsigned requests on the standard URL → 401 for all source types; 401 body identical for "wrong auth" and "format not accepted"; captured log output contains no secret, token or body
- [X] T022 [P] [US1] Queue store tests in `pkg/services/changeevents/store_queue_test.go` (`TestIntegration*`): enqueue, duplicate `(change_delivery.source_id, change_delivery.dedupe_key)` returns the original `change_delivery.event_uid`, claim with lease via `change_delivery.claimed_until`, complete clears `change_delivery.body`, purge of done rows (`data-model.md`)
- [X] T023 [P] [US1] Worker tests in `pkg/services/changeevents/worker/worker_test.go`: one annotation per delivery with the tags and `Data` of "Change event as an annotation" in `data-model.md`; nothing restricted in `Data`; source disabled or deleted between acceptance and processing → nothing written; lease expiry re-processing does not write a second annotation; test events flagged only by the server
- [X] T024 [P] [US1] Management API tests in `pkg/services/changeevents/api_test.go`: create returns credentials once, list/get responses contain no secret for any role, create/test refused without `changesources:write`, list/get refused without `changesources:read`, sources-per-org limit → 422, every route → 404 with the toggle off

### Implementation for User Story 1 (backend)

- [X] T025 [P] [US1] Implement `pkg/services/changeevents/formats/labels.go`: label merge, reserved-prefix drop, label limits (same limits as `change_source.default_labels` in `data-model.md`), link filtering, text sanitising and the stored-header allow-list, per research.md R8
- [X] T026 [P] [US1] Implement the GitHub mapper in `pkg/services/changeevents/formats/github.go` per `contracts/ingest-api.md` (Tool event mapping)
- [X] T027 [P] [US1] Implement the GitLab mapper in `pkg/services/changeevents/formats/gitlab.go` per `contracts/ingest-api.md` (Tool event mapping)
- [X] T028 [P] [US1] Implement the Argo CD mapper in `pkg/services/changeevents/formats/argocd.go` per `contracts/ingest-api.md` (Tool event mapping)
- [X] T029 [P] [US1] Implement the Generic mapper in `pkg/services/changeevents/formats/generic.go` per `contracts/ingest-api.md` (Generic body); unknown fields ignored, no org/source/test field honoured
- [X] T030 [US1] Implement source create, get and list in `pkg/services/changeevents/changeevents.go`: service-layer validation of `change_source.name`, `change_source.type`, `change_source.accepted_formats` (default and Argo CD token generation), `change_source.default_labels` and `change_source.linked_dashboards` per `data-model.md`; sources-per-org limit from settings; caller cannot set UID, credentials, `change_source.state`, `change_source.provenance` or owner org; `change_source.created_by` / `change_source.updated_by` recorded but never used for authorisation (FR-012)
- [X] T031 [US1] Implement `POST /api/change-sources`, `GET /api/change-sources` and `GET /api/change-sources/{uid}` in `pkg/services/changeevents/api.go` with swagger annotations, permission evaluators from T007 and the representations in `contracts/management-api.md`
- [X] T032 [US1] Implement `pkg/services/changeevents/store_queue.go`: enqueue, duplicate lookup, batch claim with lease, complete, fail with `change_delivery.attempts`, purge, using `change_delivery.status`, `change_delivery.dedupe_key`, `change_delivery.headers`, `change_delivery.body` and `change_delivery.is_test` as defined in `data-model.md` and research.md R6–R7
- [X] T033 [US1] Implement `pkg/services/changeevents/store_events.go` for the event record and its per-org targets: `change_event.uid`, `change_event.owner_org_id`, `change_event.source_id`, `change_event.source_uid`, `change_event.format`, `change_event.kind`, `change_event.deployment_id`, `change_event.event_time`, `change_event.received_at`, `change_event.is_test`, `change_event.raw_headers`, `change_event.raw_body`, `change_event.enrichment_status`; `change_event_target.event_id`, `change_event_target.org_id`, `change_event_target.annotation_id` (`data-model.md`)
- [X] T034 [US1] Implement `pkg/services/changeevents/ingest/auth.go`: GitHub, GitLab, Generic and Argo CD verification per the "Authentication per format" table in `contracts/ingest-api.md`, on raw bytes, using T009
- [X] T035 [P] [US1] Implement `pkg/services/changeevents/ingest/limiter.go`: per-source token bucket and failed-authentication throttle in bounded LRUs per research.md R7
- [X] T036 [US1] Implement `pkg/services/changeevents/ingest/handler.go` and register both routes with `NoAuth` in `pkg/services/changeevents/changeevents.go`: the fixed check order of research.md R4, responses of `contracts/ingest-api.md`, the standard route with no Argo CD branch, the Argo CD route on its own code path, the per-delivery log line and `grafana_change_events_deliveries_total` (depends on T025–T029, T032, T034, T035)
- [X] T037 [P] [US1] Redact the Argo CD token path segment in `pkg/middleware/loggermw/logger.go` and `pkg/middleware/request_tracing.go`, with tests beside each file asserting the token never appears in the logged path, request URI or `url.path` attribute
- [X] T038 [US1] Implement `pkg/services/changeevents/worker/annotate.go`: write one organization annotation for the owning org with the service identity (research.md R9), HTML-escaped server-composed `Text`, and the tags and `Data` of "Change event as an annotation" in `data-model.md`, dropping `service:`/`env:` tags when the tag list would exceed `[annotations] tags_length` (research.md R2)
- [X] T039 [US1] Implement `pkg/services/changeevents/worker/worker.go` and register it in `pkg/registry/backgroundsvcs/background_services.go`: in-process wake-up plus polling, claim, re-read the source and skip unless `change_source.state` is active (`data-model.md`), idempotent write (T033, T038), processing-lag histogram, purge of done deliveries; does not run when the toggle is off (depends on T032, T033, T038)
- [X] T040 [US1] Implement Send test event: `POST /api/change-sources/{uid}/test` in `pkg/services/changeevents/api.go` and the service method in `pkg/services/changeevents/changeevents.go`, building a sample delivery for the source's type, authenticating it with the real credential and passing it through the same ingest function with the server-side test flag (research.md R5, FR-007)
- [X] T041 [P] [US1] Add the Administration → Change events nav item in `pkg/services/navtree/navtreeimpl/admin.go` and the admin page routes in `pkg/api/api.go`, both gated on the toggle and `changesources:read`

### Frontend for User Story 1 (separate PR)

- [X] T042 [US1] Add source list, create and test-event endpoints to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T043 [US1] Add the admin routes behind the toggle in `public/app/routes/routes.tsx`
- [X] T044 [P] [US1] Implement `public/app/features/change-events/admin/SourcesListPage.tsx` (name, type, state, standard ingest URL, New source and Send test event actions shown only with write permission) with `SourcesListPage.test.tsx`
- [X] T045 [P] [US1] Implement the create form in `public/app/features/change-events/admin/SourceForm.tsx` (name, type, default labels, linked dashboards/folders) with `SourceForm.test.tsx`; server validation errors shown per field
- [X] T046 [P] [US1] Implement `public/app/features/change-events/admin/CredentialsReveal.tsx` and `public/app/features/change-events/admin/SetupInstructions.tsx` (ingest URL and secret with copy buttons, tool-specific steps per type, shown once from the create response and not kept in the Redux cache) with tests beside each
- [X] T047 [US1] Wire create → reveal → Send test event → result in `public/app/features/change-events/admin/SourcesListPage.tsx`, wrap all strings with `t`/`Trans` and run `make i18n-extract` (updates `public/locales/en-US/grafana.json`)

**Checkpoint**: `quickstart.md` scenario 1 passes end to end; `go test ./pkg/services/changeevents/...` is green

---

## Phase 4: User Story 2 - See what changed on dashboards, in Explore and next to alerts (Priority: P1)

**Goal**: Annotation readers see changes on dashboards (built-in Changes annotation), in the Changes drawer, in Explore and on the alert rule page; only source readers of the owning org see the raw delivery and Copy as curl.

**Independent Test**: `quickstart.md` scenario 2 — with events for two services and two environments, each surface shows exactly the matching events (including events with no `service` label) to a Viewer; the Viewer gets no raw delivery, no curl, no ingest URL.

### Tests for User Story 2

- [X] T048 [P] [US2] Timeline tests in `pkg/services/changeevents/api_read_test.go`: service/env filters include events without that label (FR-028), kind/source/`q`/limit, requires `annotations:read` on `annotations:type:organization` and nothing else, response never contains raw delivery, headers, provider error text, ingest URL or credentials; hand-built annotations tagged `service:x` are not returned
- [X] T049 [P] [US2] Restricted detail tests in `pkg/services/changeevents/api_read_test.go` — as Viewer, as admin of a non-owning org, with unknown UID (all 404/403 per `contracts/read-api.md`), and via `GET /api/annotations` (raw body absent) — and curl tests in `pkg/services/changeevents/worker/curl_test.go` with quotes, newlines, `$()` and backticks in body and headers, asserting placeholders and no working credential
- [X] T050 [P] [US2] RTL tests for hostile content in `public/app/features/change-events/components/ChangeEventDetail.test.tsx` and `public/app/features/change-events/utils/links.test.ts`: HTML/JS in message, labels and titles rendered as text; `javascript:` and `data:` links not rendered; raw delivery and Copy as curl absent without permission

### Implementation for User Story 2 (backend)

- [X] T051 [US2] Implement `GET /api/change-events` in `pkg/services/changeevents/api_read.go` per `contracts/read-api.md` (Timeline) and research.md R3: tag + time query through `annotations.Repository.Find`, label and free-text filtering in Go, bounded paging
- [X] T052 [P] [US2] Implement `pkg/services/changeevents/worker/curl.go`: Copy as curl text from stored body and allow-listed headers with POSIX single-quote escaping and placeholders (research.md R16, FR-031)
- [X] T053 [US2] Implement `GET /api/change-events/{eventUid}/delivery` in `pkg/services/changeevents/api_read.go` per `contracts/read-api.md` (Restricted event detail), reading `change_event.raw_headers`, `change_event.raw_body` and `change_event.window_note` (`data-model.md`) only when `change_event.owner_org_id` is the caller's current org and the caller holds `changesources:read` (depends on T052)

### Frontend for User Story 2 (separate PR)

- [X] T054 [US2] Add timeline and delivery endpoints to `public/app/features/change-events/api/changeEventsApi.ts` and implement `public/app/features/change-events/hooks/useChangeEvents.ts`
- [X] T055 [P] [US2] Implement `public/app/features/change-events/utils/links.ts` (http/https check on top of `textUtil.sanitizeUrl`), `public/app/features/change-events/utils/labels.ts` and `public/app/features/change-events/components/SafeLink.tsx` (`rel="noopener noreferrer"`)
- [X] T056 [US2] Implement `public/app/features/change-events/components/ChangeEventDetail.tsx` and `public/app/features/change-events/components/RawDeliveryPanel.tsx`: public fields for every reader as text nodes; View raw delivery and Copy as curl requested and rendered only when the restricted endpoint is permitted (FR-031)
- [X] T057 [P] [US2] Implement `public/app/features/change-events/components/ChangesTimeline.tsx` (kind, time, message, labels, source name, test marker; opens the detail) with `ChangesTimeline.test.tsx`, and show it as the timeline tab of the admin area in `public/app/features/change-events/admin/SourcesListPage.tsx`
- [X] T058 [US2] Implement `public/app/features/change-events/components/ChangesDrawer.tsx` (current time range, service/env from variables, free-text filter, `reportInteraction('grafana_change_events_drawer_opened')`) with `ChangesDrawer.test.tsx`
- [X] T059 [US2] Add the annotation query type `Changes` to the built-in Grafana data source in `public/app/plugins/datasource/grafana/types.ts`, `public/app/plugins/datasource/grafana/datasource.ts` and its annotation query editor under `public/app/plugins/datasource/grafana/components/`, calling the timeline with `service` = the dashboard's `$service` values; extend `public/app/plugins/datasource/grafana/datasource.test.ts`
- [X] T060 [US2] Default-on Changes annotation (FR-032): add `GET /api/change-events/linked` (permission `annotations:read`, returns only dashboard and folder UIDs from `change_source.linked_dashboards` in `data-model.md` for sources writing into the current org) in `pkg/services/changeevents/api_read.go` with a test in `api_read_test.go`, then add the Changes annotation as an ordinary, removable annotation entry when a new dashboard gets a `service` variable or the dashboard/folder is linked, in the new-dashboard and annotation-layer code under `public/app/features/dashboard-scene/scene/` (see decision 4 above; backend part ships in the backend PR)
- [X] T061 [P] [US2] Add the Changes drawer entry to dashboard controls in `public/app/features/dashboard-scene/scene/DashboardControls.tsx`, gated on the toggle, and extend `DashboardControls.test.tsx`
- [X] T062 [P] [US2] Add the Changes drawer entry, and a "show changes on graph" toggle that is off by default, to `public/app/features/explore/ExploreToolbar.tsx`
- [X] T063 [P] [US2] Add the "Changes in the last 6h" panel for the rule's `service` label to `public/app/features/alerting/unified/components/rule-viewer/Details.tsx` (new `ChangesPanel.tsx` beside it), following `public/app/features/alerting/unified/AGENTS.md`, and extend `Details.test.tsx`
- [X] T064 [US2] Run `make i18n-extract` for the new strings (`public/locales/en-US/grafana.json`)

**Checkpoint**: `quickstart.md` scenario 2 passes; US1 and US2 together are the demonstrable product

---

## Phase 5: User Story 5 - Manage the source lifecycle and respond to a leaked secret (Priority: P2)

**Goal**: Edit, rotate (with optional immediate revocation), disable, enable, delete, restore and permanent removal after retention; a disabled or deleted source writes nothing from the next delivery on.

**Independent Test**: `quickstart.md` scenario 5 — walk one source through rotate → disable → enable → delete → restore and check delivery acceptance, credential validity and history at each step; every management call as an Editor → 403.

### Tests for User Story 5

- [X] T065 [P] [US5] Lifecycle tests in `pkg/services/changeevents/lifecycle_test.go` under `testing/synctest`: rotation grace boundary at `change_source.prev_signing_secret_expires` and immediate revocation; every transition of the state diagram in `data-model.md` including `change_source.state_before_delete` restored; retention purge removes row and credentials; expired previous credentials cleared
- [X] T066 [P] [US5] API tests in `pkg/services/changeevents/api_lifecycle_test.go` (`TestIntegration*`): update with stale `change_source.version` → 409, name collision on update and on restore → 409 with rename option, restore over the per-org limit → 422, each route with a foreign-org UID → 404, each route without write permission → 403, deliveries to disabled and deleted sources → 410, restored source keeps UID, secret and earlier events
- [X] T067 [P] [US5] Audit tests in `pkg/services/changeevents/audit_test.go`: one event per create/update/delete/restore/rotate with acting user, org, source UID, operation and changed field names; no secret value in any event

### Implementation for User Story 5 (backend)

- [X] T068 [US5] Add update with optimistic concurrency on `change_source.version`, state transitions writing `change_source.state`, `change_source.state_before_delete` and `change_source.deleted_at`, credential rotation columns (`change_source.secure_prev_signing_secret`, `change_source.prev_signing_secret_expires`) and permanent delete to `pkg/services/changeevents/store.go` (`data-model.md`)
- [X] T069 [US5] Implement Update, Enable, Disable, Delete and Restore in `pkg/services/changeevents/changeevents.go` with the same validation as create (T030), the transitions of `data-model.md`, restore name-collision handling and the per-org limit on restore
- [X] T070 [US5] Implement rotation of the signing secret in `pkg/services/changeevents/credentials.go` and `pkg/services/changeevents/changeevents.go`: `revokePrevious` false keeps the previous secret until now + 24 h, true clears it in the same update (research.md R5, FR-006)
- [X] T071 [US5] Add `PUT /api/change-sources/{uid}`, `DELETE /api/change-sources/{uid}`, and `POST …/restore`, `…/enable`, `…/disable`, `…/rotate` to `pkg/services/changeevents/api.go` with swagger annotations and the errors of `contracts/management-api.md`; `GET /api/change-sources?state=deleted` lists Recently deleted
- [X] T072 [US5] Add cleanup sweeps to `pkg/services/changeevents/worker/worker.go`: permanently remove sources past `deleted_retention_days` together with their credentials, and clear expired previous credentials (research.md R17 a, e)
- [X] T073 [US5] Publish an audit event from every mutating operation in `pkg/services/changeevents/changeevents.go` (event type in `pkg/services/changeevents/models.go`) carrying changed field **names** only, per research.md R15 and FR-057

### Frontend for User Story 5 (separate PR)

- [X] T074 [US5] Add update, enable, disable, delete, restore and rotate endpoints to `public/app/features/change-events/api/changeEventsApi.ts`
- [X] T075 [US5] Extend `public/app/features/change-events/admin/SourceForm.tsx` for editing (sends `version`, shows conflict and validation errors) and extend `SourceForm.test.tsx`
- [X] T076 [P] [US5] Add a rotate dialog with the "revoke previous secret now" choice in `public/app/features/change-events/admin/RotateCredentialModal.tsx`, reusing `CredentialsReveal`, with `RotateCredentialModal.test.tsx`
- [X] T077 [P] [US5] Implement `public/app/features/change-events/admin/RecentlyDeleted.tsx` (restore, rename on collision, days remaining) with `RecentlyDeleted.test.tsx`
- [X] T078 [US5] Add enable/disable/delete row actions with confirmation to `public/app/features/change-events/admin/SourcesListPage.tsx`, hidden without write permission; run `make i18n-extract`

**Checkpoint**: `quickstart.md` scenario 5 passes

---

## Phase 6: User Story 3 - Commit and pull-request context on every marker (Priority: P2)

**Goal**: Events carry commit title, author, diff size and PR/MR number and title, fetched only from approved hosts, never delaying the event and never leaking the token.

**Independent Test**: `quickstart.md` scenario 3 — a commit on an approved host is enriched; a repository URL pointing at an unapproved, loopback or link-local host causes no outgoing request and is marked "skipped: host not approved"; `enrichment_enabled = false` makes no requests.

### Tests for User Story 3

- [X] T079 [P] [US3] Host tests in `pkg/services/changeevents/enrichment/hosts_test.go`: exact, case-insensitive, IDNA-normalised match on host and port; look-alike hosts, user-info tricks, extra path/query and invalid SHAs rejected; outgoing URL always built from the approved entry
- [X] T080 [P] [US3] Client tests in `pkg/services/changeevents/enrichment/client_test.go` against `httptest` servers: redirect to another origin not followed and token not forwarded; rebinding resolver, loopback, link-local and (by default) private addresses refused at connection time; 10 s timeout; error capture limited and token redacted; http only with `change_source_enrichment_host.allow_insecure` (`data-model.md`)
- [X] T081 [P] [US3] Enricher tests in `pkg/services/changeevents/enrichment/enricher_test.go`: one provider call per commit across ten events within 24 h, cache scope separates token and public results (FR-038), only the first 20 commits enriched, disabled setting makes no requests, provider error never prevents the event

### Implementation for User Story 3 (backend)

- [X] T082 [US3] Persist approved hosts and the enrichment token in `pkg/services/changeevents/store.go` and validate them on create and update in `pkg/services/changeevents/changeevents.go`: `change_source_enrichment_host.scheme`, `change_source_enrichment_host.host`, `change_source_enrichment_host.port`, `change_source_enrichment_host.provider`, `change_source_enrichment_host.allow_insecure`, the per-source host limit, and write-only `change_source.secure_enrichment_token` exposed only as `hasEnrichmentToken` (`data-model.md`, `contracts/management-api.md`)
- [X] T083 [P] [US3] Implement `pkg/services/changeevents/enrichment/hosts.go`: approved-host matching (public GitHub/GitLab implied by `change_source.accepted_formats`) and URL construction per research.md R12
- [X] T084 [P] [US3] Implement `pkg/services/changeevents/enrichment/client.go`: `httpclient.Provider` client with timeout, same-origin-only redirects, dialer `Control` address check honouring `enrichment_allow_private_networks`, bounded response reads and sanitised error capture (research.md R12)
- [X] T085 [P] [US3] Implement provider calls in `pkg/services/changeevents/enrichment/github.go` and `pkg/services/changeevents/enrichment/gitlab.go` (commit details and associated PR/MR, parsed into fixed structs) with `github_test.go` and `gitlab_test.go` using recorded responses
- [X] T086 [US3] Implement `pkg/services/changeevents/enrichment/enricher.go`: commit cap, bounded concurrency, `remotecache` with the key of `data-model.md` ("Derived / in-memory state"), `grafana_change_events_enrichment_requests_total` (depends on T083–T085)
- [X] T087 [US3] Call the enricher from `pkg/services/changeevents/worker/worker.go` after the annotation is written and update the annotation `Data` (`commits`, `commitsSkipped`, `enrichment`) in `pkg/services/changeevents/worker/annotate.go`; write `change_event.enrichment_status` and `change_event.enrichment_error` via `pkg/services/changeevents/store_events.go` with the values defined in `data-model.md`; return `enrichmentError` from the restricted endpoint in `pkg/services/changeevents/api_read.go`

### Frontend for User Story 3 (separate PR)

- [X] T088 [P] [US3] Add the enrichment section (write-only token field, approved hosts list with provider and allow-insecure) to `public/app/features/change-events/admin/SourceForm.tsx` and extend `SourceForm.test.tsx`
- [X] T089 [P] [US3] Show commit title, author, +/− and PR number/title in the annotation tooltip summary and in `public/app/features/change-events/components/ChangeEventDetail.tsx`; show "enrichment failed" / "skipped: host not approved" to all readers and status plus provider text only from the restricted endpoint in `RawDeliveryPanel.tsx`; extend `ChangeEventDetail.test.tsx`; run `make i18n-extract`

**Checkpoint**: `quickstart.md` scenario 3 passes

---

## Phase 7: User Story 4 - Quiet during deploys (Priority: P2)

**Goal**: With the per-source option on, `deploy.started` opens one silence per deployment, repeats extend it up to the ceiling, `deploy.finished`/`deploy.failed` expire it, and lifecycle changes expire open windows.

**Independent Test**: `quickstart.md` scenario 4 — started / started / finished for one deployment yields one silence that is created, extended and expired with the expected matchers, comment and end time; no silence without a `service` label or deployment identifier; disabling the source expires open windows within 5 s.

### Tests for User Story 4

- [X] T090 [P] [US4] State-machine tests in `pkg/services/changeevents/deploywindow/window_test.go` under `testing/synctest`, one case per row of the "Transitions" table of `change_deploy_window` in `data-model.md`, plus: matcher builder errors on empty or `service`-less labels and never includes `change_*` labels; ceiling from `change_deploy_window.opened_at`; test events and ineligible events open nothing
- [X] T091 [P] [US4] Adapter test in `pkg/services/ngalert/notifier/system_silences_test.go`: create, update and expire a silence for an org with the service identity; `createdBy` and comment as in research.md R11; existing silence limits still apply
- [X] T092 [P] [US4] Worker and lifecycle tests in `pkg/services/changeevents/worker/worker_deploywindows_test.go`: rejected or duplicate deliveries change no window; alerting unavailable → event still written, three retries, note recorded in `change_event.window_note` (`data-model.md`); disable, delete and option-off expire all open windows; with the toggle off no new window is created

### Implementation for User Story 4 (backend)

- [X] T093 [P] [US4] Add a small exported adapter for system-created silences (create, update, expire by org) in `pkg/services/ngalert/notifier/system_silences.go` and expose it from `pkg/services/ngalert/ngalert.go` for Wire
- [X] T094 [P] [US4] Define the silencer interface and its adapter binding in `pkg/services/changeevents/deploywindow/silencer.go`; add the provider to `pkg/server/wire.go` and run `make gen-go`
- [X] T095 [US4] Add deploy-window persistence to `pkg/services/changeevents/store_events.go`: row-level transactional read/update of `change_deploy_window.org_id`, `change_deploy_window.source_id`, `change_deploy_window.deployment_id`, `change_deploy_window.silence_id`, `change_deploy_window.opened_at`, `change_deploy_window.ends_at`, `change_deploy_window.closed_at`, `change_deploy_window.last_event_time`, and listing of open windows by source (`data-model.md`)
- [X] T096 [US4] Implement `pkg/services/changeevents/deploywindow/window.go`: eligibility, matcher builder, the transition table and ceiling of `change_deploy_window` in `data-model.md`, silence comment and `createdBy` per research.md R11, and `ExpireForSource(sourceID, orgIDs)` (depends on T094, T095)
- [X] T097 [US4] Validate and persist `change_source.quiet_enabled` and `change_source.quiet_window_seconds` (`data-model.md`) on create and update in `pkg/services/changeevents/changeevents.go` and `pkg/services/changeevents/store.go`
- [X] T098 [US4] Call the window state machine from `pkg/services/changeevents/worker/worker.go` for each org an event is written to, with retry and backoff; record `change_event.window_note` and the annotation `Data.deployWindow` status word (`data-model.md`) through `pkg/services/changeevents/worker/annotate.go`
- [X] T099 [US4] Expire open windows synchronously from Disable, Delete and "option turned off" in `pkg/services/changeevents/changeevents.go`, add a background retry sweep and the sweep closing windows past `change_deploy_window.ends_at` in `pkg/services/changeevents/worker/worker.go`, and maintain `grafana_change_events_open_deploy_windows`

### Frontend for User Story 4 (separate PR)

- [X] T100 [P] [US4] Add the Quiet during deploys section (switch, window length) to `public/app/features/change-events/admin/SourceForm.tsx` with the credential-holder warning from spec D7, and extend `SourceForm.test.tsx`
- [X] T101 [P] [US4] Show a link to the event on the Silences page for silences whose `createdBy` is `change-source:<uid>`, in `public/app/features/alerting/unified/components/silences/SilenceMetadataGrid.tsx`, building an in-app route from a pattern-checked event UID and never rendering a URL taken from the silence; extend `SilenceMetadataGrid.test.tsx` with crafted `createdBy`/comment values
- [X] T102 [P] [US4] Show the deploy-window status and, when permitted, `deployWindowNote` in `public/app/features/change-events/components/ChangeEventDetail.tsx`; run `make i18n-extract`

**Checkpoint**: `quickstart.md` scenario 4 passes

---

## Phase 8: User Story 6 - One source, several tools (Priority: P3)

**Goal**: One source accepts several formats; adding Argo CD to an existing source reveals its secret URL once; the URL can be regenerated; formats that are not enabled are refused.

**Independent Test**: `quickstart.md` scenario 6 — enable Generic and Argo CD on one source, send one delivery of each and see both recorded on that source with their format; the Argo CD body on the standard URL → 401; a format that is not enabled → 401; the log contains no token.

### Tests for User Story 6

- [X] T103 [P] [US6] Tests in `pkg/services/changeevents/api_formats_test.go`: update adding `argocd` returns `argoCDIngestUrl` once and never again; removing it clears current and previous tokens and the old URL → 401; rotate `argoCDIngestUrl` with and without `revokePrevious` under `testing/synctest` (`change_source.prev_argocd_token_expires`, `data-model.md`); spec US6 scenarios 1–4 against the ingest handler

### Implementation for User Story 6

- [X] T104 [US6] Handle changes to `change_source.accepted_formats` on update in `pkg/services/changeevents/changeevents.go` and `pkg/services/changeevents/store.go`: generate `change_source.secure_argocd_token` when `argocd` is added and return the URL in that update's response; clear `change_source.secure_argocd_token`, `change_source.secure_prev_argocd_token` and `change_source.prev_argocd_token_expires` when it is removed (`data-model.md`, `contracts/management-api.md`)
- [X] T105 [US6] Support `"credential": "argoCDIngestUrl"` in rotation in `pkg/services/changeevents/credentials.go` and `pkg/services/changeevents/api.go`, independent of the signing secret, with the same grace/revoke choice
- [X] T106 [P] [US6] Add the accepted-formats multi-select to `public/app/features/change-events/admin/SourceForm.tsx`, reveal the Argo CD URL once after an update that adds it, add "Regenerate Argo CD URL" to `public/app/features/change-events/admin/RotateCredentialModal.tsx`, and show per-format steps in `SetupInstructions.tsx`; extend the tests beside each; run `make i18n-extract` (frontend PR)

**Checkpoint**: `quickstart.md` scenario 6 passes

---

## Phase 9: User Story 7 - Feed several organizations from one source (Priority: P3)

**Goal**: A source also posts to other organizations, but only ones where the person adding them holds change-source write permission; target orgs can see and stop inbound sources; fan-out does not depend on the person who set it up.

**Independent Test**: `quickstart.md` scenario 7 — a user with write permission in orgs A and B but not C can add B and cannot add C (form and direct API); events then appear in A and B only; org B can list and stop the inbound source.

### Tests for User Story 7

- [X] T107 [P] [US7] Permission tests in `pkg/services/changeevents/targets_test.go`: adding an org as Viewer there, as non-member, with a nonexistent org ID (same 403, nothing saved), via direct API call, by a service account; unrelated edit by a user lacking permission in existing targets keeps them; removal always allowed; owning org refused; duplicates collapsed; limit on `change_source_target` rows per source from `data-model.md`
- [X] T108 [P] [US7] Fan-out tests in `pkg/services/changeevents/worker/worker_fanout_test.go`: event written to owner and stored targets with identical labels; deliveries carrying org-like fields change nothing (FR-044); raw delivery not readable from a target org; deleted target org is skipped and dropped while the others still receive; fan-out continues after the adding user is removed; deploy windows open per org and expire when a target is removed
- [X] T109 [P] [US7] Inbound tests in `pkg/services/changeevents/api_targets_test.go`: `GET /inbound` exposes only UID, name and owner org; `DELETE /inbound/{uid}` removes this org only and needs write permission; `GET /target-orgs` lists only orgs where the caller holds write permission

### Implementation for User Story 7 (backend)

- [X] T110 [US7] Add target persistence to `pkg/services/changeevents/store.go`: `change_source_target.source_id`, `change_source_target.org_id`, `change_source_target.added_by`, `change_source_target.created`, listing by source and by target org (`data-model.md`)
- [X] T111 [US7] Implement `pkg/services/changeevents/targets.go`: `added = requested − stored`, evaluation of `changesources:write` for the acting user in each added org, all-or-nothing refusal, the picker query and the inbound view, per research.md R10
- [X] T112 [US7] Call the target check from create and update in `pkg/services/changeevents/changeevents.go` (in the service, not the handler) and return `alsoPostTo` in the read representation
- [X] T113 [US7] Add `GET /api/change-sources/target-orgs`, `GET /api/change-sources/inbound` and `DELETE /api/change-sources/inbound/{uid}` to `pkg/services/changeevents/api.go` with swagger annotations, registered before the `{uid}` routes
- [X] T114 [US7] Fan out in `pkg/services/changeevents/worker/worker.go` and `pkg/services/changeevents/worker/annotate.go`: one annotation per stored target org with the service identity for that org, recorded in `change_event_target.org_id` / `change_event_target.annotation_id` (`data-model.md`); deploy windows per org through T096
- [X] T115 [US7] Expire the affected open windows when a target is removed (update or inbound delete) in `pkg/services/changeevents/changeevents.go`, and add the sweep that removes sources and targets of organizations that no longer exist to `pkg/services/changeevents/worker/worker.go` (research.md R17 d)

### Frontend for User Story 7 (separate PR)

- [X] T116 [P] [US7] Add the Also post to picker (options from `target-orgs`; existing targets the user cannot manage shown as removable but not re-addable; 403 from the server surfaced) to `public/app/features/change-events/admin/SourceForm.tsx` and extend `SourceForm.test.tsx`
- [X] T117 [P] [US7] Implement `public/app/features/change-events/admin/InboundSources.tsx` (owner org, source name, Stop posting here) with `InboundSources.test.tsx`, add its endpoints to `public/app/features/change-events/api/changeEventsApi.ts`, and run `make i18n-extract`

**Checkpoint**: `quickstart.md` scenario 7 passes

---

## Phase 10: User Story 8 - Manage sources as code (Priority: P3)

**Goal**: Server admins provision sources for any org from files; provisioned sources are read-only in the UI and API; automation gets the same outcomes as the UI through the management API.

**Independent Test**: `quickstart.md` scenario 8 — a provisioning file with two sources in two orgs yields both sources, marked provisioned, after start-up; `PUT`/`DELETE` on them → 403.

### Tests for User Story 8

- [X] T118 [P] [US8] Reader tests in `pkg/services/provisioning/changesources/config_reader_test.go` with files under `pkg/services/provisioning/changesources/testdata/`: valid file, org by ID and by name, `$__env{}` / `$__file{}` expansion, missing or short `signingSecret`, missing `argoCDToken` when `argocd` is accepted, `deleteChangeSources`
- [X] T119 [P] [US8] Provisioner tests in `pkg/services/provisioning/changesources/changesources_test.go` (`TestIntegration*`): upsert by org and UID or name, `change_source.provenance` set as defined in `data-model.md`, targets set without the permission check (FR-042), re-run is idempotent; and API tests in `pkg/services/changeevents/api_provenance_test.go`: every mutating route on a provisioned source → 403 with the provisioning message

### Implementation for User Story 8

- [X] T120 [P] [US8] Implement `pkg/services/provisioning/changesources/types.go` and `pkg/services/provisioning/changesources/config_reader.go` for the file format in `contracts/provisioning-and-config.md`, following `pkg/services/provisioning/datasources/`
- [X] T121 [US8] Implement the provisioner in `pkg/services/provisioning/changesources/changesources.go` (upsert, delete list, supplied secrets encrypted via T009, same validation as the API except the target permission check) and call it from `pkg/services/provisioning/provisioning.go` on start-up and reload, only when the toggle is on
- [X] T122 [US8] Refuse every API mutation (update, rotate, enable, disable, delete, restore; Send test event stays allowed) for sources whose `change_source.provenance` marks them as file-provisioned (`data-model.md`) in `pkg/services/changeevents/changeevents.go`
- [X] T123 [US8] Run `make swagger-gen` and commit the generated spec so the management API in `pkg/services/changeevents/api.go` is usable by the Terraform provider; check every route and model of `contracts/management-api.md` is present
- [X] T124 [P] [US8] Show a "Provisioned" badge and disable edit, rotate, delete and restore for provisioned sources in `public/app/features/change-events/admin/SourcesListPage.tsx` and `SourceForm.tsx`, with tests; run `make i18n-extract` (frontend PR)

**Checkpoint**: `quickstart.md` scenario 8 passes; all stories work independently

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Things that span stories

- [X] T125 [P] Implement `pkg/services/changeevents/usagestats.go` with `usagestats_test.go`: the statistics named in `contracts/provisioning-and-config.md` (Usage statistics), FR-058
- [X] T126 Add the sweep deleting `change_event` rows whose annotations no longer exist in any org to `pkg/services/changeevents/worker/worker.go` (research.md R17 c) with a test in `worker_test.go`
- [X] T127 [P] Add a cross-surface secret test in `pkg/services/changeevents/secrets_leak_test.go`: after create, rotate, deliveries and enrichment, scan timeline, annotation, list/get, inbound and audit payloads and captured logs for the signing secret, Argo CD token, enrichment token and raw body (SC-007)
- [X] T128 [P] Add a benchmark in `pkg/services/changeevents/ingest/handler_bench_test.go` for acknowledgement time at 50 deliveries/s and record the result against SC-002 in the PR description
- [X] T129 [P] Write feature documentation in `docs/sources/administration/change-events/index.md` following `docs/AGENTS.md`: setup per tool, permissions, Quiet during deploys including the D7 credential warning, Argo CD URL redaction for reverse-proxy logs (O4), per-instance rate limits in HA (O7), service-account limitation for Also post to (O6)
- [X] T130 [P] Document the HTTP API in `docs/sources/developer-resources/api-reference/http-api/change-events.md`, the `[change_events]` settings in `docs/sources/setup-grafana/configure-grafana/_index.md`, and file provisioning in `docs/sources/administration/provisioning/index.md`
- [X] T131 Add one Playwright journey (create source → Send test event → marker on a dashboard) in `e2e-playwright/various-suite/change-events.spec.ts`, adding any missing selectors with the `add-e2e-selectors` skill
- [X] T132 Run `make lint-go && pnpm lint && pnpm typecheck`, then `make gen-go gen-feature-toggles swagger-gen i18n-extract && git diff --exit-code`, and fix what they report
- [X] T133 Run every scenario and the observability check of `specs/001-change-events/quickstart.md` against a local instance with the toggle on, then confirm the toggle-off product is unchanged
- [X] T134 Prepare the backend and frontend PR summaries listing research.md open points O1–O8 and decision 4 above for sign-off; stop for human approval before any `git push`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: needs Setup; blocks every story
- **US1 (Phase 3)**: needs Foundational
- **US2 (Phase 4)**: needs Foundational; needs US1's worker (T038, T039) to have real events, though its endpoints can be tested with seeded annotations
- **US5 (Phase 5)**: needs US1's create path (T030, T031)
- **US3 (Phase 6)** and **US4 (Phase 7)**: need US1's worker; use US5's update path to edit their settings (settings can be set at creation without US5)
- **US6 (Phase 8)**: needs US1 (ingest routes) and US5 (update, rotate)
- **US7 (Phase 9)**: needs US1 (worker) and US5 (update); T114's per-org windows need US4, and are skipped if US4 is not delivered
- **US8 (Phase 10)**: needs US5 (mutating routes to refuse); provisions US3/US4/US7 fields when those stories exist
- **Polish (Phase 11)**: after the stories being shipped

### Story dependency graph

```text
Setup → Foundational → US1 ─┬─► US2
                            ├─► US5 ─┬─► US6
                            │        ├─► US7 (windows per org also need US4)
                            │        └─► US8
                            ├─► US3
                            └─► US4
```

### PR tracks (plan.md delivery sequence)

| Plan step | Track | Tasks |
|---|---|---|
| 1 | backend | T001, T002, T004–T013, T030, T031, T041, T065–T073 |
| 2 | backend | T017–T029, T032–T040, T048, T049, T051–T053, T060 (route), T103–T105 |
| 3 | backend | T090–T099 |
| 4 | backend | T079–T087 |
| 5 | backend | T107–T115 |
| 6 | backend | T118–T123, T125–T130 |
| 7 | frontend | T003, T014–T016, T042–T047, T074–T078, T088, T100, T106, T116, T117, T124 |
| 8 | frontend | T050, T054–T064, T089, T101, T102, T131 |

### Within Each User Story

- Test tasks are written with, and may be written before, the code they cover; each must fail without it
- Models and store before service; service before handlers; backend before the frontend that calls it
- Tasks touching the same file (`changeevents.go`, `api.go`, `store.go`, `worker.go`, `SourceForm.tsx`, `changeEventsApi.ts`) are sequential even across stories

### Parallel Opportunities

- Setup: T002 and T003 beside T001
- Foundational: T006, T007, T008 together; then T011, T013–T016 alongside T012
- US1: all test tasks T017–T024 together; mappers T025–T029 together; T035, T037 and T041 beside the main chain; frontend T044–T046 together
- After US1: US2, US5, US3 and US4 backend work can be staffed in parallel, as long as edits to the shared files above are coordinated
- Frontend tasks marked [P] in different stories touch different files unless they name `SourceForm.tsx`

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 (different files):
Task: "Mapper tests in pkg/services/changeevents/formats/*_test.go"                 # T017
Task: "Label tests in pkg/services/changeevents/formats/labels_test.go"             # T018
Task: "Authentication tests in pkg/services/changeevents/ingest/auth_test.go"       # T019
Task: "Limiter tests in pkg/services/changeevents/ingest/limiter_test.go"           # T020

# Format mappers (pure functions, one file each):
Task: "GitHub mapper in pkg/services/changeevents/formats/github.go"                # T026
Task: "GitLab mapper in pkg/services/changeevents/formats/gitlab.go"                # T027
Task: "Argo CD mapper in pkg/services/changeevents/formats/argocd.go"               # T028
Task: "Generic mapper in pkg/services/changeevents/formats/generic.go"              # T029
```

## Parallel Example: User Story 3

```bash
Task: "Approved-host matching in pkg/services/changeevents/enrichment/hosts.go"     # T083
Task: "Guarded HTTP client in pkg/services/changeevents/enrichment/client.go"       # T084
Task: "Provider calls in pkg/services/changeevents/enrichment/github.go, gitlab.go" # T085
```

## Parallel Example: User Story 4

```bash
Task: "System silence adapter in pkg/services/ngalert/notifier/system_silences.go"  # T093
Task: "Silencer interface in pkg/services/changeevents/deploywindow/silencer.go"    # T094
Task: "Silences page link in .../silences/SilenceMetadataGrid.tsx"                  # T101
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1 (backend block first, then frontend block)
4. **Stop and validate** with `quickstart.md` scenario 1, including every negative check
5. Demo behind the toggle; events are visible through the existing annotations API and tag queries

### Incremental Delivery

1. Setup + Foundational → US1 → validate (MVP)
2. US2 → changes visible where people investigate; this is the first release worth showing users
3. US5 → safe off-switch and recovery; required before production pipelines are connected
4. US3 and US4 in either order
5. US6, US7, US8 as needed by design partners
6. Polish, then PR summaries and human approval (T134)

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Backend A: US1 ingest path (T017–T023, T025–T029, T032–T039); Backend B: US1 management path (T024, T030, T031, T040, T041) then US5; Frontend: T014–T016, then US1 admin screens
3. After US1: Backend A → US4 then US7; Backend B → US3 then US8; Frontend → US2 surfaces, then the form sections of each story

---

## Notes

- [P] = different files, no dependency on an incomplete task
- [Story] labels map tasks to spec.md user stories
- `data-model.md` is the single source for field constraints; if a constraint changes there, tasks need no edit
- Security rules and their proving tests are listed in plan.md "Security design"; each is covered by a test task above (T019–T021, T023, T024, T048–T050, T065–T067, T079–T081, T090, T092, T101, T107–T109, T127)
- Comments in code only for non-obvious "why", no links in comments (AGENTS.md)
- Commit after each task or logical group; do not push without human approval
